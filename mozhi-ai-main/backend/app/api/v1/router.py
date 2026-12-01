import base64
import json
import logging
import os
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal, get_db
from app.core.languages import get_languages_for_provider
from app.core.security import get_current_user_optional, read_validated_upload
from app.models.db_models import ProcessingJob, Translation, User, UserSetting
from app.providers.translation_provider import ProviderError, TranslationRouter, get_translation_router
from app.schemas.translation import (
    DetectLanguageRequest,
    DetectLanguageResponse,
    HistoryItemResponse,
    JobStatusResponse,
    SpeechGenerateRequest,
    TextTranslateRequest,
    TranslationResponse,
    UserSettingsSchema,
    WebsiteTranslateRequest,
)
from app.services.documents.document_service import DocumentService
from app.services.media.video_service import extract_audio_from_video, segments_to_srt, segments_to_vtt
from app.services.ocr.ocr_service import OCRService
from app.services.speech.speech_service import SpeechService
from app.services.translation.language_detector import detect_language_local
from app.services.website.website_service import UnsafeURLError, extract_article_from_url

router = APIRouter()

IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "bmp", "heic"}
AUDIO_EXTENSIONS = {"mp3", "wav", "m4a", "aac", "ogg", "flac", "webm"}
DOCUMENT_EXTENSIONS = {"pdf", "docx", "txt", "pptx", "xlsx"}
VIDEO_EXTENSIONS = {"mp4", "webm", "mov", "mkv"}


def _save_history(
    db: Session,
    user: Optional[User],
    input_type: str,
    source_language: str,
    target_language: str,
    original_text: str,
    translated_text: str,
    style: str,
    provider: str,
) -> None:
    record = Translation(
        user_id=user.id if user else None,
        input_type=input_type,
        source_language=source_language,
        target_language=target_language,
        original_text=original_text[:50000],
        translated_text=translated_text[:50000],
        translation_style=style,
        provider=provider,
        status="completed",
    )
    db.add(record)
    db.commit()


@router.get("/health")
async def health_check():
    settings = get_settings()
    from app.providers.translation_provider import is_valid_api_key
    return {
        "status": "ok",
        "app_name": settings.APP_NAME,
        "gemini_configured": is_valid_api_key(settings.GEMINI_API_KEY),
        "openai_configured": is_valid_api_key(settings.OPENAI_API_KEY),
    }


@router.get("/languages")
async def list_languages(provider: Optional[str] = Query(default=None)):
    langs = get_languages_for_provider(provider)
    return {"languages": [lang.model_dump() for lang in langs]}


@router.post("/detect-language", response_model=DetectLanguageResponse)
async def detect_language(payload: DetectLanguageRequest):
    return detect_language_local(payload.text)


@router.post("/translate/text", response_model=TranslationResponse)
async def translate_text(
    payload: TextTranslateRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    start = time.perf_counter()
    local_detect = detect_language_local(payload.text)
    source_lang = payload.source_language
    if source_lang == "auto":
        source_lang = local_detect.detected_language

    translation_router = get_translation_router()
    try:
        translated, detected, provider = await translation_router.translate(
            text=payload.text,
            source_language=source_lang,
            target_language=payload.target_language,
            style=payload.style,
        )
    except ProviderError as err:
        # Fallback to local Tamil Seq2Seq translator if source is Tamil or auto
        pipeline = get_tamilvision_pipeline()
        if pipeline and pipeline.translator and (source_lang in ("ta", "auto") or local_detect.detected_language == "ta"):
            try:
                translated = pipeline.translator.translate(payload.text)
                detected = "ta"
                provider = "tamil_seq2seq_transformer"
            except Exception:
                raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(err))
        else:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(err))

    duration_ms = int((time.perf_counter() - start) * 1000)
    if payload.save_history:
        _save_history(
            db,
            user,
            "text",
            detected,
            payload.target_language,
            payload.text,
            translated,
            payload.style,
            provider,
        )

    return TranslationResponse(
        request_id=str(uuid.uuid4()),
        status="completed",
        detected_language=detected,
        target_language=payload.target_language,
        original_content=payload.text,
        translated_content=translated,
        processing_duration_ms=duration_ms,
        provider=provider,
        metadata={"is_mixed": local_detect.is_mixed, "is_tanglish": local_detect.is_tanglish},
    )


@router.post("/translate/image", response_model=TranslationResponse)
async def translate_image(
    file: UploadFile = File(...),
    source_language: str = Form("auto"),
    target_language: str = Form("en"),
    style: str = Form("Natural"),
    save_history: bool = Form(True),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    start = time.perf_counter()
    image_bytes, safe_name = await read_validated_upload(file, IMAGE_EXTENSIONS)

    ocr_service = OCRService()
    extracted_text = ""
    ocr_provider = "unknown"
    regions = []

    try:
        extracted_text, ocr_provider, regions = await ocr_service.extract_text(
            image_bytes, file.content_type or "image/png"
        )
    except Exception as err:
        # Fallback to local TamilVisionPipeline OCR
        pipeline = get_tamilvision_pipeline()
        if pipeline:
            try:
                tv_res = pipeline.extract_text_from_image(image_bytes)
                extracted_text = tv_res.get("extracted_tamil", "")
                ocr_provider = f"tamilvision_{tv_res.get('ocr_engine', 'local')}"
                regions = tv_res.get("lines", [])
            except Exception:
                pass
        if not extracted_text:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(err))

    # Check for Thirukkural literary match
    pipeline = get_tamilvision_pipeline()
    kural_match = None
    if pipeline and pipeline.thirukkural_engine and extracted_text:
        kural_match = pipeline.thirukkural_engine.match_couplet(extracted_text, min_similarity=0.55)

    if kural_match:
        translated = kural_match["english_translation"]
        detected = "ta"
        trans_provider = "thirukkural_literary_db"
    else:
        translation_router = get_translation_router()
        detected = source_language
        try:
            translated, detected, trans_provider = await translation_router.translate(
                text=extracted_text,
                source_language=source_language,
                target_language=target_language,
                style=style,
            )
        except ProviderError as err:
            # Fallback to local Seq2Seq translation model
            if pipeline and pipeline.translator and (detected in ("ta", "auto") or source_language in ("ta", "auto")):
                try:
                    translated = pipeline.translator.translate(extracted_text)
                    trans_provider = "tamil_seq2seq_transformer"
                    detected = "ta"
                except Exception:
                    raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(err))
            else:
                raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(err))

    duration_ms = int((time.perf_counter() - start) * 1000)
    meta = {
        "filename": safe_name,
        "regions": regions,
        "is_thirukkural": bool(kural_match),
        "thirukkural": kural_match,
    }

    if save_history:
        _save_history(
            db,
            user,
            "image",
            detected,
            target_language,
            extracted_text,
            translated,
            style,
            f"{ocr_provider}+{trans_provider}",
        )

    return TranslationResponse(
        request_id=str(uuid.uuid4()),
        status="completed",
        detected_language=detected,
        target_language=target_language,
        original_content=extracted_text,
        translated_content=translated,
        processing_duration_ms=duration_ms,
        provider=f"{ocr_provider}+{trans_provider}",
        metadata=meta,
    )


@router.post("/translate/audio", response_model=TranslationResponse)
async def translate_audio(
    file: UploadFile = File(...),
    source_language: str = Form("auto"),
    target_language: str = Form("en"),
    style: str = Form("Natural"),
    save_history: bool = Form(True),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    start = time.perf_counter()
    audio_bytes, safe_name = await read_validated_upload(file, AUDIO_EXTENSIONS)

    speech_service = SpeechService()
    try:
        transcript, detected, segments, speech_provider = await speech_service.transcribe(
            audio_bytes, file.content_type or "audio/mp3", safe_name
        )
    except ProviderError as err:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(err))

    translation_router = get_translation_router()
    try:
        translated, detected_final, trans_provider = await translation_router.translate(
            text=transcript,
            source_language=source_language if source_language != "auto" else detected,
            target_language=target_language,
            style=style,
        )
    except ProviderError as err:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(err))

    # Translate individual segments if present
    for seg in segments:
        try:
            seg_trans, _, _ = await translation_router.translate(
                text=seg.original_text,
                source_language=detected_final,
                target_language=target_language,
                style=style,
            )
            seg.translated_text = seg_trans
        except Exception:
            seg.translated_text = ""

    duration_ms = int((time.perf_counter() - start) * 1000)
    if save_history:
        _save_history(
            db,
            user,
            "audio",
            detected_final,
            target_language,
            transcript,
            translated,
            style,
            f"{speech_provider}+{trans_provider}",
        )

    return TranslationResponse(
        request_id=str(uuid.uuid4()),
        status="completed",
        detected_language=detected_final,
        target_language=target_language,
        original_content=transcript,
        translated_content=translated,
        segments=segments,
        processing_duration_ms=duration_ms,
        provider=f"{speech_provider}+{trans_provider}",
        metadata={
            "filename": safe_name,
            "srt": segments_to_srt(segments, use_translated=True) if segments else "",
            "vtt": segments_to_vtt(segments, use_translated=True) if segments else "",
        },
    )


async def _process_document_job(
    job_id: str,
    file_bytes: bytes,
    filename: str,
    source_language: str,
    target_language: str,
    style: str,
):
    db = SessionLocal()
    start = time.perf_counter()
    try:
        job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
        if not job or job.status == "cancelled":
            return
        job.status = "processing"
        job.progress = 20.0
        job.status_message = "Extracting document content..."
        db.commit()

        doc_service = DocumentService()
        extracted_text, page_count, warnings = await doc_service.extract_text(file_bytes, filename)

        job.progress = 55.0
        job.status_message = f"Translating {page_count} page(s)..."
        db.commit()

        translation_router = get_translation_router()
        translated, detected, provider = await translation_router.translate(
            text=extracted_text,
            source_language=source_language,
            target_language=target_language,
            style=style,
        )

        duration_ms = int((time.perf_counter() - start) * 1000)
        result = TranslationResponse(
            request_id=job_id,
            status="completed",
            detected_language=detected,
            target_language=target_language,
            original_content=extracted_text,
            translated_content=translated,
            processing_duration_ms=duration_ms,
            warnings=warnings,
            provider=provider,
            metadata={"filename": filename, "page_count": page_count},
        )
        job.status = "completed"
        job.progress = 100.0
        job.status_message = "Completed"
        job.result_json = result.model_dump_json()
        job.completed_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:
        job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
        if job:
            job.status = "failed"
            job.error_message = str(exc)
            job.completed_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()


@router.post("/translate/document")
async def translate_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    source_language: str = Form("auto"),
    target_language: str = Form("en"),
    style: str = Form("Natural"),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    file_bytes, safe_name = await read_validated_upload(file, DOCUMENT_EXTENSIONS)
    job = ProcessingJob(
        user_id=user.id if user else None,
        job_type="document",
        progress=5.0,
        status="queued",
        status_message="Queued for document extraction...",
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    background_tasks.add_task(
        _process_document_job,
        job.id,
        file_bytes,
        safe_name,
        source_language,
        target_language,
        style,
    )
    return {"job_id": job.id, "status": job.status, "progress": job.progress}


@router.post("/translate/video", response_model=TranslationResponse)
async def translate_video(
    file: UploadFile = File(...),
    source_language: str = Form("auto"),
    target_language: str = Form("en"),
    style: str = Form("Natural"),
    save_history: bool = Form(True),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    start = time.perf_counter()
    video_bytes, safe_name = await read_validated_upload(file, VIDEO_EXTENSIONS)
    ext = safe_name.rsplit(".", 1)[-1].lower()

    try:
        audio_bytes = await extract_audio_from_video(video_bytes, ext=ext)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    speech_service = SpeechService()
    try:
        transcript, detected, segments, speech_provider = await speech_service.transcribe(
            audio_bytes, "audio/mp3", f"{safe_name}.mp3"
        )
    except ProviderError as err:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(err))

    translation_router = get_translation_router()
    try:
        translated, detected_final, trans_provider = await translation_router.translate(
            text=transcript,
            source_language=source_language if source_language != "auto" else detected,
            target_language=target_language,
            style=style,
        )
    except ProviderError as err:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(err))

    for seg in segments:
        try:
            seg_trans, _, _ = await translation_router.translate(
                text=seg.original_text,
                source_language=detected_final,
                target_language=target_language,
                style=style,
            )
            seg.translated_text = seg_trans
        except Exception:
            seg.translated_text = ""

    duration_ms = int((time.perf_counter() - start) * 1000)
    if save_history:
        _save_history(
            db,
            user,
            "video",
            detected_final,
            target_language,
            transcript,
            translated,
            style,
            f"{speech_provider}+{trans_provider}",
        )

    return TranslationResponse(
        request_id=str(uuid.uuid4()),
        status="completed",
        detected_language=detected_final,
        target_language=target_language,
        original_content=transcript,
        translated_content=translated,
        segments=segments,
        processing_duration_ms=duration_ms,
        provider=f"{speech_provider}+{trans_provider}",
        metadata={
            "filename": safe_name,
            "srt": segments_to_srt(segments, use_translated=True) if segments else "",
            "vtt": segments_to_vtt(segments, use_translated=True) if segments else "",
        },
    )


@router.post("/translate/website", response_model=TranslationResponse)
async def translate_website(
    payload: WebsiteTranslateRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    start = time.perf_counter()
    try:
        article = await extract_article_from_url(str(payload.url))
    except UnsafeURLError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Failed to extract article from URL: {exc}",
        )

    content = article["content"] or ""
    title = article.get("title") or ""
    combined = f"# {title}\n\n{content}" if title else content

    translation_router = get_translation_router()
    try:
        translated, detected, provider = await translation_router.translate(
            text=combined[:30000],
            source_language=payload.source_language,
            target_language=payload.target_language,
            style=payload.style,
        )
    except ProviderError as err:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(err))

    duration_ms = int((time.perf_counter() - start) * 1000)
    if payload.save_history:
        _save_history(
            db,
            user,
            "website",
            detected,
            payload.target_language,
            combined,
            translated,
            payload.style,
            provider,
        )

    return TranslationResponse(
        request_id=str(uuid.uuid4()),
        status="completed",
        detected_language=detected,
        target_language=payload.target_language,
        original_content=combined,
        translated_content=translated,
        processing_duration_ms=duration_ms,
        provider=provider,
        metadata={"url": str(payload.url), "title": title},
    )


@router.post("/speech/generate")
async def generate_speech(payload: SpeechGenerateRequest):
    # Browser Speech Synthesis API is used by default on frontend;
    # this endpoint provides structured TTS metadata or cloud TTS hook.
    return {
        "status": "browser_tts_recommended",
        "language": payload.language,
        "text": payload.text,
        "speed": payload.speed,
        "message": "Use browser SpeechSynthesis API or configure Google Cloud TTS.",
    }


@router.get("/jobs/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str, db: Session = Depends(get_db)):
    job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    result = TranslationResponse(**json.loads(job.result_json)) if job.result_json else None
    return JobStatusResponse(
        job_id=job.id,
        job_type=job.job_type,
        status=job.status,
        progress=job.progress,
        status_message=job.status_message,
        result=result,
        error_message=job.error_message,
        created_at=job.created_at,
        completed_at=job.completed_at,
    )


@router.delete("/jobs/{job_id}")
async def cancel_job(job_id: str, db: Session = Depends(get_db)):
    job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    if job.status in ("queued", "processing"):
        job.status = "cancelled"
        job.status_message = "Cancelled by user"
        db.commit()
    return {"job_id": job.id, "status": job.status}


@router.get("/history", response_model=List[HistoryItemResponse])
async def get_history(
    input_type: Optional[str] = Query(default=None),
    language: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=50, le=200),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    query = db.query(Translation)
    if user:
        query = query.filter(Translation.user_id == user.id)
    if input_type:
        query = query.filter(Translation.input_type == input_type)
    if language:
        query = query.filter(
            (Translation.source_language == language) | (Translation.target_language == language)
        )
    if search:
        like = f"%{search}%"
        query = query.filter(
            (Translation.original_text.ilike(like)) | (Translation.translated_text.ilike(like))
        )
    return query.order_by(Translation.created_at.desc()).limit(limit).all()


@router.patch("/history/{item_id}/favorite")
async def toggle_favorite(item_id: str, db: Session = Depends(get_db)):
    item = db.query(Translation).filter(Translation.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="History item not found.")
    item.is_favorite = not item.is_favorite
    db.commit()
    return {"id": item.id, "is_favorite": item.is_favorite}


@router.delete("/history/{item_id}")
async def delete_history_item(item_id: str, db: Session = Depends(get_db)):
    item = db.query(Translation).filter(Translation.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="History item not found.")
    db.delete(item)
    db.commit()
    return {"deleted": True, "id": item_id}


@router.delete("/history")
async def clear_history(
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    query = db.query(Translation)
    if user:
        query = query.filter(Translation.user_id == user.id)
    deleted = query.delete()
    db.commit()
    return {"cleared": deleted}


@router.get("/settings", response_model=UserSettingsSchema)
async def get_user_settings(
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    if not user:
        return UserSettingsSchema()
    setting = db.query(UserSetting).filter(UserSetting.user_id == user.id).first()
    if not setting:
        return UserSettingsSchema()
    return UserSettingsSchema(
        default_source_language=setting.default_source_language,
        default_target_language=setting.default_target_language,
        preferred_theme=setting.preferred_theme,
        translation_style=setting.translation_style,
        preferred_voice=setting.preferred_voice,
        history_enabled=setting.history_enabled,
    )


@router.put("/settings", response_model=UserSettingsSchema)
async def update_user_settings(
    payload: UserSettingsSchema,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    if not user:
        return payload
    setting = db.query(UserSetting).filter(UserSetting.user_id == user.id).first()
    if not setting:
        setting = UserSetting(user_id=user.id)
        db.add(setting)
    setting.default_source_language = payload.default_source_language
    setting.default_target_language = payload.default_target_language
    setting.preferred_theme = payload.preferred_theme
    setting.translation_style = payload.translation_style
    setting.preferred_voice = payload.preferred_voice
    setting.history_enabled = payload.history_enabled
    db.commit()
    return payload


@router.websocket("/live/translate")
async def live_translate_ws(websocket: WebSocket):
    await websocket.accept()
    translation_router = get_translation_router()
    try:
        while True:
            data = await websocket.receive_json()
            text = (data.get("text") or "").strip()
            source_lang = data.get("source_language", "auto")
            target_lang = data.get("target_language", "en")
            style = data.get("style", "Natural")

            if not text:
                continue

            try:
                translated, detected, provider = await translation_router.translate(
                    text=text,
                    source_language=source_lang,
                    target_language=target_lang,
                    style=style,
                )
                await websocket.send_json(
                    {
                        "status": "ok",
                        "original_text": text,
                        "translated_text": translated,
                        "detected_language": detected,
                        "provider": provider,
                    }
                )
            except ProviderError as err:
                await websocket.send_json({"status": "error", "detail": str(err)})
    except WebSocketDisconnect:
        pass


# =====================================================================
# TamilVision AI - Phase 9 End-to-End Integrated OCR & Translation APIs
# =====================================================================

_tamilvision_pipeline = None
_tamilvision_lock = threading.Lock()

def get_tamilvision_pipeline():
    global _tamilvision_pipeline
    if _tamilvision_pipeline is None:
        with _tamilvision_lock:
            if _tamilvision_pipeline is None:
                try:
                    import sys
                    import os
                    # Locate TamilVision-AI directory robustly
                    candidate_paths = [
                        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..", "TamilVision-AI")),
                        os.path.abspath(os.path.join(os.getcwd(), "TamilVision-AI")),
                        os.path.abspath(os.path.join(os.getcwd(), "..", "TamilVision-AI")),
                        r"c:\Users\srini\OneDrive\Desktop\moli AI AN\TamilVision-AI"
                    ]
                    for p in candidate_paths:
                        if os.path.isdir(p) and p not in sys.path:
                            sys.path.insert(0, p)
                            break
                    from ml.pipeline.integrated_pipeline import TamilVisionPipeline
                    _tamilvision_pipeline = TamilVisionPipeline()
                except Exception as e:
                    import logging
                    logging.getLogger("uvicorn").warning("Failed to initialize TamilVisionPipeline: %s", e)
    return _tamilvision_pipeline


@router.post("/tamilvision/ocr")
async def tamilvision_ocr_extract(
    file: UploadFile = File(...)
):
    """
    Extracts Tamil text from an uploaded document or camera image using custom OCR.
    """
    pipeline = get_tamilvision_pipeline()
    if pipeline is None:
        raise HTTPException(status_code=500, detail="TamilVision OCR Pipeline unavailable")

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Empty image file uploaded")

    try:
        res = pipeline.extract_text_from_image(image_bytes)
        return {
            "status": "success",
            "filename": file.filename,
            "extracted_tamil": res["extracted_tamil"],
            "line_count": res["line_count"],
            "lines": res["lines"],
            "ocr_engine": res["ocr_engine"],
            "ocr_latency_ms": res["ocr_latency_ms"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR processing failed: {str(e)}")


@router.post("/tamilvision/translate-image")
async def tamilvision_translate_image(
    file: UploadFile = File(...)
):
    """
    Full end-to-end processing: Image Upload -> Tamil OCR -> Thirukkural Intelligence -> English Translation.
    """
    pipeline = get_tamilvision_pipeline()
    if pipeline is None:
        raise HTTPException(status_code=500, detail="TamilVision Pipeline unavailable")

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Empty image file uploaded")

    try:
        res = pipeline.process(image_input=image_bytes)
        return {
            "status": "success",
            "filename": file.filename,
            "source_tamil": res["source_tamil"],
            "translated_english": res["translated_english"],
            "is_thirukkural": res["is_thirukkural"],
            "thirukkural_metadata": res["thirukkural_metadata"],
            "pipeline_timing": res["pipeline_timing"],
            "timing_ms": res["pipeline_timing"],
            "engines_used": res["engines_used"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline execution failed: {str(e)}")


@router.get("/tamilvision/kural/{kural_no}")
async def get_thirukkural_by_number(kural_no: int):
    """
    Retrieves a Thirukkural couplet (1-1330) with G.U. Pope translation and classical commentaries.
    """
    pipeline = get_tamilvision_pipeline()
    if pipeline is None or pipeline.thirukkural_engine is None:
        raise HTTPException(status_code=500, detail="Thirukkural Engine unavailable")

    kural = pipeline.thirukkural_engine.get_by_id(kural_no)
    if not kural:
        raise HTTPException(status_code=404, detail=f"Thirukkural #{kural_no} not found")
    return kural


@router.get("/tamilvision/kural-search")
async def search_thirukkural(
    q: Optional[str] = Query(None, description="Search term"),
    query: Optional[str] = Query(None, description="Search term alias"),
    limit: int = Query(default=5, ge=1, le=20)
):
    """
    Searches Thirukkural couplets by Tamil keyword or concept.
    """
    search_term = q or query
    if not search_term or len(search_term.strip()) < 2:
        raise HTTPException(status_code=422, detail="Search query 'q' or 'query' must be at least 2 characters")

    pipeline = get_tamilvision_pipeline()
    if pipeline is None or pipeline.thirukkural_engine is None:
        raise HTTPException(status_code=500, detail="Thirukkural Engine unavailable")

    results = pipeline.thirukkural_engine.search(search_term.strip(), limit=limit)
    return {"query": search_term.strip(), "count": len(results), "results": results}


# =====================================================================
# TamilVision AI - Phase 13: 156-Class Handwritten Character OCR API
# =====================================================================

_hwcr_model = None
_hwcr_vocab = None

def get_hwcr_engine():
    global _hwcr_model, _hwcr_vocab
    if _hwcr_model is None:
        try:
            import os, sys, torch
            proj_root = r"c:\Users\srini\OneDrive\Desktop\moli AI AN\TamilVision-AI"
            if proj_root not in sys.path:
                sys.path.insert(0, proj_root)
            from ml.ocr.hwcr.hwcr_model import TamilHWCRResNet
            from ml.ocr.hwcr.hwcr_vocab import TamilHWCRVocab

            vocab_path = os.path.join(proj_root, "ml", "checkpoints", "ocr", "hwcr_classes.json")
            _hwcr_vocab = TamilHWCRVocab(vocab_path)

            ckpt_path = os.path.join(proj_root, "ml", "checkpoints", "ocr", "best_hwcr_resnet.pt")
            if not os.path.exists(ckpt_path):
                ckpt_path = r"D:\TamilVision-AI-Data\checkpoints\ocr\best_hwcr_resnet.pt"

            _hwcr_model = TamilHWCRResNet(num_classes=len(_hwcr_vocab), in_channels=1)
            ckpt = torch.load(ckpt_path, map_location="cpu")
            _hwcr_model.load_state_dict(ckpt.get("model_state_dict", ckpt))
            _hwcr_model.eval()
        except Exception as e:
            import logging
            logging.getLogger("uvicorn").warning("Failed to initialize HWCR engine: %s", e)
    return _hwcr_model, _hwcr_vocab


@router.post("/tamilvision/hwcr/classify")
async def classify_handwritten_character(
    file: UploadFile = File(...)
):
    """
    Classifies an isolated handwritten Tamil character across 156 fine-grained classes.
    Returns Top-5 predicted characters with confidence scores.
    """
    import cv2, numpy as np, torch, time
    model, vocab = get_hwcr_engine()
    if model is None or vocab is None:
        raise HTTPException(status_code=500, detail="HWCR engine unavailable")

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Empty image file uploaded")

    t0 = time.perf_counter()
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise HTTPException(status_code=400, detail="Invalid image format")

    # Resize to 32x32 and normalize to [-1.0, 1.0]
    resized = cv2.resize(img, (32, 32), interpolation=cv2.INTER_AREA)
    norm = (resized.astype(np.float32) / 127.5) - 1.0
    tensor = torch.from_numpy(norm).unsqueeze(0).unsqueeze(0)

    topk_probs, topk_ids = model.predict_topk(tensor, k=5)
    lat = round((time.perf_counter() - t0) * 1000.0, 2)

    probs = topk_probs[0].tolist()
    ids = topk_ids[0].tolist()

    predictions = []
    for p, cid in zip(probs, ids):
        predictions.append({
            "character": vocab.decode(cid),
            "class_id": cid,
            "confidence": round(p, 4)
        })

    return {
        "status": "success",
        "filename": file.filename,
        "top_character": predictions[0]["character"],
        "top1_character": predictions[0]["character"],
        "top1_confidence": predictions[0]["confidence"],
        "top_predictions": predictions,
        "top5": predictions,
        "latency_ms": lat,
        "inference_ms": lat
    }


# =====================================================================
# TamilVision AI - Phase 14: Multi-Page PDF & Layout Analysis API
# =====================================================================

_pdf_pipeline = None

def get_pdf_pipeline():
    global _pdf_pipeline
    if _pdf_pipeline is None:
        try:
            import os, sys
            proj_root = r"c:\Users\srini\OneDrive\Desktop\moli AI AN\TamilVision-AI"
            if proj_root not in sys.path:
                sys.path.insert(0, proj_root)
            from ml.pipeline.pdf_pipeline import TamilPDFPipeline
            vision_pipe = get_tamilvision_pipeline()
            _pdf_pipeline = TamilPDFPipeline(vision_pipeline=vision_pipe)
        except Exception as e:
            import logging
            logging.getLogger("uvicorn").warning("Failed to initialize PDF pipeline: %s", e)
    return _pdf_pipeline


@router.post("/tamilvision/pdf/translate")
async def tamilvision_translate_pdf(
    file: UploadFile = File(...),
    max_pages: Optional[int] = Query(default=10, ge=1, le=50)
):
    """
    Translates multi-page Tamil PDF documents with Document Layout Analysis (DLA),
    multi-column detection, reading order preservation, and Thirukkural detection.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF documents are supported at this endpoint")

    pdf_pipe = get_pdf_pipeline()
    if pdf_pipe is None:
        raise HTTPException(status_code=500, detail="PDF Processing Pipeline unavailable")

    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="Empty PDF file uploaded")

    try:
        res = pdf_pipe.process_pdf(pdf_bytes, max_pages=max_pages)
        html_report = pdf_pipe.generate_html_report(res, document_name=file.filename)
        return {
            "status": "success",
            "filename": file.filename,
            "page_count": res["page_count"],
            "pages": res["pages"],
            "full_extracted_tamil": res["full_extracted_tamil"],
            "full_translated_english": res["full_translated_english"],
            "detected_thirukkurals": res["detected_thirukkurals"],
            "total_processing_ms": res["total_processing_ms"],
            "average_ms_per_page": res["average_ms_per_page"],
            "html_report": html_report
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF translation failed: {str(e)}")


# ---------------------------------------------------------------------------
# TamilVision AI - Phase 16: Bilingual Voice & Text-to-Speech (TTS) API
# ---------------------------------------------------------------------------
_tts_engine = None


def get_tts_engine():
    global _tts_engine
    if _tts_engine is None:
        try:
            candidates = [
                os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..", "TamilVision-AI")),
                os.path.abspath(os.path.join(os.getcwd(), "TamilVision-AI")),
                os.path.abspath(os.path.join(os.getcwd(), "..", "TamilVision-AI")),
                r"c:\Users\srini\OneDrive\Desktop\moli AI AN\TamilVision-AI"
            ]
            for c in candidates:
                if os.path.exists(c) and c not in sys.path:
                    sys.path.insert(0, c)
            from ml.audio.tts_engine import BilingualTTSEngine
            _tts_engine = BilingualTTSEngine()
        except Exception as e:
            logging.getLogger("uvicorn").warning("Failed to initialize TTS engine: %s", e)
    return _tts_engine


@router.get("/tamilvision/tts")
@router.post("/tamilvision/tts")
async def tamilvision_synthesize_speech(
    text: str = Query(..., description="Text to synthesize"),
    lang: Optional[str] = Query(default="auto", description="Language code: ta, en, or auto")
):
    """
    Synthesizes natural spoken Tamil or English speech and returns streaming MP3 audio.
    """
    tts = get_tts_engine()
    if tts is None:
        raise HTTPException(status_code=500, detail="Voice synthesis engine unavailable")
    try:
        audio_bytes = tts.synthesize(text=text, lang=lang)
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={"Content-Disposition": 'inline; filename="speech.mp3"'}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Speech synthesis failed: {str(e)}")


@router.post("/tamilvision/tts/bilingual")
async def tamilvision_synthesize_bilingual(
    data: dict
):
    """
    Synthesizes both Tamil and English spoken audio simultaneously.
    Returns base64 data URLs for seamless web playback.
    """
    tts = get_tts_engine()
    if tts is None:
        raise HTTPException(status_code=500, detail="Voice synthesis engine unavailable")
    tamil_text = data.get("tamil_text", "")
    english_text = data.get("english_text", "")
    try:
        res = {"status": "success"}
        if tamil_text and tamil_text.strip():
            ta_bytes = tts.synthesize(tamil_text, lang="ta")
            res["tamil_audio_base64"] = f"data:audio/mp3;base64,{base64.b64encode(ta_bytes).decode('ascii')}"
        if english_text and english_text.strip():
            en_bytes = tts.synthesize(english_text, lang="en")
            res["english_audio_base64"] = f"data:audio/mp3;base64,{base64.b64encode(en_bytes).decode('ascii')}"
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Bilingual synthesis failed: {str(e)}")


# ---------------------------------------------------------------------------
# TamilVision AI - Phase 19: Live Telemetry & Observability API
# ---------------------------------------------------------------------------
@router.get("/tamilvision/telemetry")
async def tamilvision_telemetry():
    """
    Returns real-time telemetry, stage latencies, cache metrics, and system resources.
    """
    try:
        from ml.monitoring.metrics_collector import collector
        return collector.get_summary()
    except Exception as e:
        return {"status": "degraded", "error": str(e)}


# ---------------------------------------------------------------------------
# TamilVision AI - Khasi Trained Bidirectional Translation API
# ---------------------------------------------------------------------------
@router.post("/tamilvision/khasi/translate", response_model=TranslationResponse)
async def tamilvision_khasi_translate(payload: TextTranslateRequest):
    """
    Direct inference endpoint for the trained Khasi <-> English Seq2Seq model,
    with optional cloud API fallback when direction is outside kha <-> en.
    """
    start = time.perf_counter()
    local_detect = detect_language_local(payload.text)
    src = (payload.source_language or "auto").lower()
    if src == "auto":
        src = local_detect.detected_language
    tgt = (payload.target_language or "en").lower()

    if src == tgt:
        return TranslationResponse(
            request_id=str(uuid.uuid4()),
            status="completed",
            detected_language=src,
            target_language=tgt,
            original_content=payload.text,
            translated_content=payload.text.strip(),
            processing_duration_ms=int((time.perf_counter() - start) * 1000),
            provider="passthrough",
            metadata={"is_mixed": local_detect.is_mixed, "is_tanglish": local_detect.is_tanglish},
        )

    from app.providers.translation_provider import KhasiTrainedProvider

    provider_used = "khasi_trained"
    try:
        translated, detected = await KhasiTrainedProvider().translate(
            text=payload.text,
            source_language=src,
            target_language=tgt,
            style=payload.style,
        )
    except ProviderError:
        translation_router = get_translation_router()
        try:
            translated, detected, provider_used = await translation_router.translate(
                text=payload.text,
                source_language=src,
                target_language=tgt,
                style=payload.style,
            )
        except ProviderError as err:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(err))

    duration_ms = int((time.perf_counter() - start) * 1000)
    return TranslationResponse(
        request_id=str(uuid.uuid4()),
        status="completed",
        detected_language=detected,
        target_language=tgt,
        original_content=payload.text,
        translated_content=translated,
        processing_duration_ms=duration_ms,
        provider=provider_used,
        metadata={"is_mixed": local_detect.is_mixed, "is_tanglish": local_detect.is_tanglish},
    )





