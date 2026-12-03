/**
 * Mozhi AI / Anbu Tamil - High-Accuracy Mobile & Standalone Translation Engine
 * Handles all 20 supported languages (including Tamil, Tanglish, and Khasi) smoothly
 * on Android APK and offline environments without breaking down:
 *   1. 20-language script + Tanglish + Khasi detector & linguistic preprocessor
 *   2. Bundled offline TM pack (/data/mobile_tm_pack.json: 5,000 Khasi pairs + 18 languages)
 *      & classical Thirukkural couplets (/data/thirukkural.json: 1,330 couplets)
 *   3. Multi-chunk neural online cascade (Google gtx NMT -> MyMemory UTF-8 byte-safe)
 *      with automatic English-pivot support for Khasi <-> all 19 other languages
 *   4. Zero-crash offline dictionary & phrase composition fallback
 */

import type { TranslationResponse, TranslationStyle } from './types';

export function isCapacitorNative(): boolean {
  if (typeof window === 'undefined') return false;
  const w = window as any;
  if (w.Capacitor?.isNativePlatform?.()) return true;
  const proto = window.location?.protocol || '';
  return proto === 'capacitor:' || proto === 'ionic:' || proto === 'file:';
}

const SCRIPT_RANGES: Array<[string, number, number]> = [
  ['ta', 0x0b80, 0x0bff],
  ['hi', 0x0900, 0x097f],
  ['te', 0x0c00, 0x0c7f],
  ['ml', 0x0d00, 0x0d7f],
  ['kn', 0x0c80, 0x0cff],
  ['bn', 0x0980, 0x09ff],
  ['gu', 0x0a80, 0x0aff],
  ['pa', 0x0a00, 0x0a7f],
  ['ar', 0x0600, 0x06ff],
  ['ja', 0x3040, 0x30ff],
  ['ko', 0xac00, 0xd7af],
  ['zh', 0x4e00, 0x9fff],
  ['ru', 0x0400, 0x04ff],
];

const TANGLISH_LEXICON: Record<string, string> = {
  naan: 'நான்',
  naanga: 'நாங்கள்',
  nee: 'நீ',
  neenga: 'நீங்கள்',
  avan: 'அவன்',
  ava: 'அவள்',
  aval: 'அவள்',
  avar: 'அவர்',
  avanga: 'அவர்கள்',
  naam: 'நாம்',
  namma: 'நம்ம',
  en: 'என்',
  ennoda: 'என்னோட',
  enaku: 'எனக்கு',
  enakku: 'எனக்கு',
  unaku: 'உனக்கு',
  unakku: 'உனக்கு',
  ungaluku: 'உங்களுக்கு',
  ungalukku: 'உங்களுக்கு',
  nalaiku: 'நாளைக்கு',
  naalaiku: 'நாளைக்கு',
  nalai: 'நாளை',
  innaiku: 'இன்னைக்கு',
  inniku: 'இன்னைக்கு',
  indru: 'இன்று',
  nethu: 'நேத்து',
  ippo: 'இப்போ',
  eppo: 'எப்போ',
  epdi: 'எப்படி',
  eppadi: 'எப்படி',
  enna: 'என்ன',
  enga: 'எங்கே',
  enge: 'எங்கே',
  yen: 'ஏன்',
  yaar: 'யார்',
  evlo: 'எவ்வளவு',
  irukinga: 'இருக்கீங்க',
  irukkeenga: 'இருக்கீங்க',
  iruken: 'இருக்கேன்',
  irukken: 'இருக்கேன்',
  iruka: 'இருக்கா',
  iruku: 'இருக்கு',
  irukku: 'இருக்கு',
  poganum: 'போகணும்',
  ponum: 'போகணும்',
  poren: 'போறேன்',
  poringa: 'போறீங்க',
  ponga: 'போங்க',
  varanum: 'வரணும்',
  varen: 'வரேன்',
  vaanga: 'வாங்க',
  varum: 'வரும்',
  varuma: 'வருமா',
  venum: 'வேணும்',
  vendum: 'வேண்டும்',
  venaam: 'வேண்டாம்',
  vendaam: 'வேண்டாம்',
  sollunga: 'சொல்லுங்க',
  sollu: 'சொல்லு',
  theriyum: 'தெரியும்',
  theriyala: 'தெரியல',
  theriyadhu: 'தெரியாது',
  puriyuthu: 'புரியுது',
  puriyala: 'புரியல',
  pannunga: 'பண்ணுங்க',
  panra: 'பண்ற',
  panren: 'பண்றேன்',
  saaptingala: 'சாப்பிட்டீங்களா',
  saptingala: 'சாப்பிட்டீங்களா',
  saapten: 'சாப்பிட்டேன்',
  sapten: 'சாப்பிட்டேன்',
  vanakkam: 'வணக்கம்',
  nandri: 'நன்றி',
  romba: 'ரொம்ப',
  konjam: 'கொஞ்சம்',
  nalla: 'நல்ல',
  nallathu: 'நல்லது',
  illai: 'இல்லை',
  illa: 'இல்ல',
  aama: 'ஆமா',
  seri: 'சரி',
  thanni: 'தண்ணி',
  veedu: 'வீடு',
  veetuku: 'வீட்டுக்கு',
  kalyanam: 'கல்யாணம்',
  kaasu: 'காசு',
  neram: 'நேரம்',
  peru: 'பேரு',
  mazhai: 'மழை',
  kudunga: 'குடுங்க',
  machan: 'மச்சான்',
  thambi: 'தம்பி',
  anna: 'அண்ணா',
  akka: 'அக்கா',
  amma: 'அம்மா',
  appa: 'அப்பா',
  innum: 'இன்னும்',
  mudiyum: 'முடியும்',
  mudiyala: 'முடியல',
  seekiram: 'சீக்கிரம்',
  kandippa: 'கண்டிப்பா',
};

const TANGLISH_SET = new Set(Object.keys(TANGLISH_LEXICON));

const KHASI_MARKERS = new Set([
  'ka', 'ki', 'jong', 'kaba', 'kiba', 'nga', 'phi', 'ngi', 'ym', 'ynda',
  'hynrei', 'kumno', 'khublei', 'shaphang', 'jinglong', 'pyrthei', 'baroh',
  'ïa', 'ia', 'jingïathuh', 'kyrteng', 'sngew', 'sngewbha', 'kane', 'kata',
  'kine', 'dei', 'sha', 'ban', 'iing', 'ïing', 'shnong',
  'mynta', 'bha', 'blei', 'khasi', 'leit', 'wan', 'shano', 'hangno',
  'hangne', 'shane', 'balei', 'kwah', 'bam', 'pule', 'kot', 'skul',
  'khynnah', 'ngam', 'phim', 'ngim', 'tip', 'hooid', 'shibun',
  'sngi', 'miet', 'mynsngi', 'slem', 'syaid', 'lada', 'kumta', 'shong',
  'thiah', 'kren', 'iarap', 'ïarap', 'ieit',
]);

const STRONG_KHASI = new Set([
  'khublei', 'kumno', 'sngewbha', 'jingïathuh', 'jinglong', 'pyrthei',
  'shaphang', 'hynrei', 'kiba', 'kaba', 'kane', 'kine', 'iing', 'ïing',
  'shnong', 'mynta', 'khasi', 'khynnah', 'hangne', 'hangno', 'shano',
  'shane', 'balei', 'ngam', 'phim', 'ngim', 'nga', 'ngi', 'shibun',
  'kyrteng', 'hooid', 'syaid', 'kwah', 'thiah', 'mynsngi', 'jong',
  'iarap', 'ïarap', 'ieit', 'ynda', 'kumta',
]);

export function detectMobileLanguage(text: string): { lang: string; isTanglish: boolean } {
  const counts: Record<string, number> = {};
  for (const ch of text) {
    const cp = ch.codePointAt(0) || 0;
    for (const [code, start, end] of SCRIPT_RANGES) {
      if (cp >= start && cp <= end) {
        counts[code] = (counts[code] || 0) + 1;
        break;
      }
    }
  }
  const entries = Object.entries(counts);
  if (entries.length > 0) {
    entries.sort((a, b) => b[1] - a[1]);
    return { lang: entries[0][0], isTanglish: false };
  }

  const latinWords = text.toLowerCase().match(/[a-z]+/g) || [];
  const tHits = latinWords.filter((w) => TANGLISH_SET.has(w));
  if (tHits.length >= 2 || (latinWords.length <= 5 && tHits.length >= 1)) {
    return { lang: 'ta', isTanglish: true };
  }

  const khaWords = text.toLowerCase().match(/[a-z\u00C0-\u024F]+/g) || [];
  const kHits = khaWords.filter((w) => KHASI_MARKERS.has(w));
  const hasKhaDiac = /[ïÏñÑ]/.test(text);
  const hasJing = khaWords.some((w) => w.startsWith('jing') && w.length >= 6);
  const hasStrong = kHits.some((w) => STRONG_KHASI.has(w));
  if (kHits.length >= 2 || (kHits.length >= 1 && (hasKhaDiac || hasJing || hasStrong))) {
    return { lang: 'kha', isTanglish: false };
  }

  return { lang: 'en', isTanglish: false };
}

export function normalizeTanglishToTamil(text: string): string {
  return text.replace(/[A-Za-z]+/g, (tok) => TANGLISH_LEXICON[tok.toLowerCase()] || tok);
}

export function preprocessKhasiMobile(text: string): string {
  return text
    .trim()
    .replace(/\bia\b/g, 'ïa')
    .replace(/\bIa\b/g, 'Ïa')
    .replace(/\biing\b/gi, 'ïing')
    .replace(/\biarap\b/gi, 'ïarap')
    .replace(/\bkhasi\b/g, 'Khasi');
}

const CORE_KHA_TO_EN: Record<string, string> = {
  'kumno phi long': 'How are you?',
  'phi long kumno': 'How are you?',
  'phi long kumno mynta': 'How are you today?',
  'shano phi leit': 'Where are you going?',
  'phi leit shano': 'Where are you going?',
  'nga long bha': 'I am fine.',
  'nga long bha khublei': 'I am fine, thank you.',
  'nga sngew bha': 'I feel good.',
  'nga kwah ban bam ja': 'I want to eat.',
  'kaei ka kyrteng jong phi': 'What is your name?',
  'khublei': 'Thank you.',
  'khublei shibun': 'Thank you very much.',
  'sngewbha ai um ia nga': 'Please give me water.',
  'phi lah ban iarap ia nga': 'Can you help me?',
  'nga ieit ia ka ri jong nga': 'I love my country.',
  'nga leit sha iing': 'I am going home.',
  'nga leit sha skul': 'I am going to school.',
  'u khynnah u pule kot': 'The boy reads books.',
  'ka sngi ka syaid bha': 'The sun is shining brightly.',
  'ka pyrthei ka long kaba bha': 'The world is good.',
  'balei phi wan slem': 'Why did you come late?',
  'phi tip': 'Do you know?',
  'ngam tip': 'I do not know.',
  'hooid': 'Yes.',
  'em': 'No.',
  'wan shane': 'Come here.',
  'shong hangne': 'Sit here.',
};

const CORE_EN_TO_KHA: Record<string, string> = {
  'how are you': 'Kumno phi long?',
  'how are you doing': 'Phi long kumno?',
  'how are you today': 'Phi long kumno mynta ka sngi?',
  'where are you going': 'Shano phi leit?',
  'hello': 'Khublei!',
  'hello how are you': 'Khublei, kumno phi long?',
  'i am fine': 'Nga long bha.',
  'i want to eat': 'Nga kwah ban bam ja.',
  'i want to eat food': 'Nga kwah ban bam jingbam.',
  'what is your name': 'Kaei ka kyrteng jong phi?',
  'thank you': 'Khublei.',
  'thank you very much': 'Khublei shibun.',
  'please give me water': 'Sngewbha ai um ïa nga.',
  'can you help me': 'Phi lah ban ïarap ïa nga?',
  'i love my country': 'Nga ieit ïa ka ri jong nga.',
  'i am going home': 'Nga leit sha ïing.',
  'i am going to school': 'Nga leit sha skul.',
  'good morning': 'Khublei step ba bha.',
  'good night': 'Miet ba suk.',
  'do you know': 'Phi tip?',
  'i do not know': 'Ngam tip.',
  'yes': 'Hooid.',
  'no': 'Em.',
  'come here': 'Wan shane.',
  'welcome': 'Pdiang sngewbha.',
  'work from home': 'Ka jingtrei na ïing.',
};

const KHA_WORD_EN: Record<string, string> = {
  nga: 'I',
  phi: 'you',
  ngi: 'we',
  ngam: 'I do not',
  phim: 'you do not',
  ym: 'not',
  leit: 'go',
  wan: 'come',
  kwah: 'want',
  bam: 'eat',
  ja: 'rice',
  um: 'water',
  pule: 'read',
  kot: 'book',
  skul: 'school',
  iing: 'home',
  shano: 'where',
  hangno: 'where',
  hangne: 'here',
  kumno: 'how',
  balei: 'why',
  khublei: 'thank you',
  sngewbha: 'please',
  bha: 'good',
  bha_end: 'well',
  shibun: 'very much',
  mynta: 'today',
  sngi: 'sun / day',
  step: 'morning',
  miet: 'night',
  khynnah: 'child',
  pyrthei: 'world',
  blei: 'God',
  ieit: 'love',
  ri: 'country',
  kyrteng: 'name',
  iarap: 'help',
  tip: 'know',
  hooid: 'yes',
  em: 'no',
  sha: 'to',
  na: 'from',
  ha: 'in',
  ia: '',
  ka: '',
  ki: '',
  u: '',
  ban: 'to',
  long: 'am/is',
  don: 'have',
  slem: 'late',
};

const EN_WORD_KHA: Record<string, string> = {
  i: 'nga',
  me: 'nga',
  my: 'jong nga',
  you: 'phi',
  your: 'jong phi',
  we: 'ngi',
  go: 'leit',
  going: 'leit',
  come: 'wan',
  want: 'kwah',
  eat: 'bam',
  food: 'jingbam',
  water: 'um',
  read: 'pule',
  book: 'kot',
  books: 'kot',
  school: 'skul',
  home: 'ïing',
  house: 'ïing',
  where: 'shano',
  here: 'hangne',
  how: 'kumno',
  why: 'balei',
  hello: 'khublei',
  thanks: 'khublei',
  thank: 'khublei',
  please: 'sngewbha',
  good: 'ba bha',
  very: 'shibun',
  today: 'mynta ka sngi',
  morning: 'step',
  night: 'miet',
  child: 'khynnah',
  children: 'ki khynnah',
  world: 'pyrthei',
  god: 'U Blei',
  love: 'ieit',
  country: 'ri',
  name: 'kyrteng',
  help: 'ïarap',
  know: 'tip',
  yes: 'hooid',
  no: 'em',
  to: 'sha',
  from: 'na',
  in: 'ha',
  the: 'ka',
  is: 'ka long',
  am: 'long',
  are: 'long',
};

interface MobileTMPack {
  khasi: [string, string][];
  multilingual: Record<string, [string, string][]>;
}

interface KuralEntry {
  Line1: string;
  Line2: string;
  Translation: string;
}

let tmPackCache: MobileTMPack | null = null;
let tmPackPromise: Promise<MobileTMPack | null> | null = null;
let kuralCache: KuralEntry[] | null = null;

function normKey(s: string): string {
  return s
    .normalize('NFC')
    .toLowerCase()
    .replace(/[ïÏ]/g, 'i')
    .replace(/[ñÑ]/g, 'n')
    .replace(/["'`.,!?;:()[\]{}<>/\\|@#$%^&*_+=~-]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

export async function loadMobileTMPack(): Promise<MobileTMPack | null> {
  if (tmPackCache) return tmPackCache;
  if (tmPackPromise) return tmPackPromise;
  tmPackPromise = (async () => {
    try {
      const res = await fetch('/data/mobile_tm_pack.json');
      if (res.ok) {
        tmPackCache = (await res.json()) as MobileTMPack;
        return tmPackCache;
      }
    } catch {
      // Safe no-op in node/vitest or unavailable bundle
    }
    return null;
  })();
  return tmPackPromise;
}

async function loadKurals(): Promise<KuralEntry[]> {
  if (kuralCache) return kuralCache;
  try {
    const res = await fetch('/data/thirukkural.json');
    if (res.ok) {
      const data = await res.json();
      if (Array.isArray(data?.kural)) {
        kuralCache = data.kural as KuralEntry[];
        return kuralCache;
      }
    }
  } catch {
    // Ignore
  }
  return [];
}

function jaccardSim(a: string, b: string): number {
  const sa = new Set(a.split(' ').filter(Boolean));
  const sb = new Set(b.split(' ').filter(Boolean));
  if (sa.size === 0 || sb.size === 0) return 0;
  let inter = 0;
  for (const w of sa) {
    if (sb.has(w)) inter++;
  }
  return inter / (sa.size + sb.size - inter);
}

export async function translateKhasiMobile(text: string, dir: 'kha->en' | 'en->kha'): Promise<string> {
  const key = normKey(text);
  if (!key) return text;

  const core = dir === 'kha->en' ? CORE_KHA_TO_EN : CORE_EN_TO_KHA;
  if (core[key]) return core[key];

  const pack = await loadMobileTMPack();
  if (pack?.khasi?.length) {
    const srcIdx = dir === 'en->kha' ? 0 : 1;
    const tgtIdx = dir === 'en->kha' ? 1 : 0;
    for (const pair of pack.khasi) {
      if (normKey(pair[srcIdx]) === key) {
        return pair[tgtIdx];
      }
    }
    let bestScore = 0;
    let bestVal = '';
    for (const pair of pack.khasi) {
      const sim = jaccardSim(key, normKey(pair[srcIdx]));
      if (sim > bestScore) {
        bestScore = sim;
        bestVal = pair[tgtIdx];
      }
    }
    if (bestScore >= 0.72 && bestVal) return bestVal;
  }

  // Compositional word/phrase translation so unseen Khasi never fails
  const dict = dir === 'kha->en' ? KHA_WORD_EN : EN_WORD_KHA;
  const words = key.split(' ').filter(Boolean);
  const mapped = words.map((w) => (dict[w] !== undefined ? dict[w] : w)).filter(Boolean);
  if (mapped.length > 0) {
    const joined = mapped.join(' ').replace(/\s+/g, ' ').trim();
    return joined.charAt(0).toUpperCase() + joined.slice(1) + (text.trim().endsWith('?') ? '?' : '.');
  }
  return text;
}

const MYMEMORY_ERROR_MARKERS = [
  'QUERY LENGTH LIMIT',
  'PLEASE SELECT TWO DISTINCT',
  'IS AN INVALID',
  'MYMEMORY WARNING',
  'NO QUERY SPECIFIED',
];

function isMyMemoryError(s: string): boolean {
  const up = (s || '').toUpperCase();
  return MYMEMORY_ERROR_MARKERS.some((m) => up.includes(m));
}

function splitUtf8Chunks(text: string): string[] {
  if (text.length <= 280 && new TextEncoder().encode(text).length <= 380) return [text];
  const parts = text.split(/(\n+|[.!?;]\s+)/);
  const chunks: string[] = [];
  let cur = '';
  for (const p of parts) {
    const cand = cur + p;
    if (cand.length <= 280 && new TextEncoder().encode(cand).length <= 380) {
      cur = cand;
    } else {
      if (cur) chunks.push(cur);
      cur = p;
    }
  }
  if (cur) chunks.push(cur);
  return chunks;
}

async function googleGtxTranslate(text: string, sl: string, tl: string): Promise<string | null> {
  try {
    const gMap: Record<string, string> = { zh: 'zh-CN' };
    const s = gMap[sl] || sl;
    const t = gMap[tl] || tl;
    const url = `https://translate.googleapis.com/translate_a/single?client=gtx&sl=${encodeURIComponent(s)}&tl=${encodeURIComponent(t)}&dt=t&q=${encodeURIComponent(text)}`;
    const controller = new AbortController();
    const tid = setTimeout(() => controller.abort(), 7000);
    const res = await fetch(url, { signal: controller.signal });
    clearTimeout(tid);
    if (!res.ok) return null;
    const data = await res.json();
    if (!Array.isArray(data?.[0])) return null;
    const out = data[0].map((seg: any) => (Array.isArray(seg) ? seg[0] || '' : '')).join('').trim();
    return out && out !== text.trim() ? out : null;
  } catch {
    return null;
  }
}

async function myMemoryTranslate(text: string, sl: string, tl: string): Promise<string | null> {
  const chunks = splitUtf8Chunks(text);
  const outs: string[] = [];
  for (const ch of chunks) {
    if (!ch.trim()) {
      outs.push(ch);
      continue;
    }
    try {
      const url = `https://api.mymemory.translated.net/get?q=${encodeURIComponent(ch)}&langpair=${encodeURIComponent(`${sl}|${tl}`)}`;
      const controller = new AbortController();
      const tid = setTimeout(() => controller.abort(), 7000);
      const res = await fetch(url, { signal: controller.signal });
      clearTimeout(tid);
      if (!res.ok) return null;
      const data = await res.json();
      if (data?.responseStatus && data.responseStatus !== 200) return null;
      let tr = (data?.responseData?.translatedText || '').trim();
      if (!tr || tr === ch || isMyMemoryError(tr)) {
        tr = '';
        if (Array.isArray(data?.matches)) {
          for (const m of data.matches) {
            const c = (m.translation || '').trim();
            if (c && c !== ch && !isMyMemoryError(c)) {
              tr = c;
              break;
            }
          }
        }
      }
      outs.push(tr || ch);
    } catch {
      return null;
    }
  }
  const merged = outs.join('').trim();
  return merged && merged !== text.trim() && !isMyMemoryError(merged) ? merged : null;
}

async function lookupOfflinePair(text: string, sl: string, tl: string): Promise<string | null> {
  const key = normKey(text);
  if (!key) return null;

  if (sl === 'ta' && tl === 'en') {
    const kurals = await loadKurals();
    for (const k of kurals) {
      const coupletNorm = normKey(`${k.Line1} ${k.Line2}`);
      if (coupletNorm === key || jaccardSim(key, coupletNorm) >= 0.72) {
        return k.Translation;
      }
    }
  }

  const pack = await loadMobileTMPack();
  if (!pack) return null;

  const lookupEnTo = (lang: string, k: string): string | null => {
    const arr = lang === 'kha' ? pack.khasi : pack.multilingual[lang];
    if (!arr) return null;
    for (const [enT, tgtT] of arr) {
      if (normKey(enT) === k) return tgtT;
    }
    return null;
  };
  const lookupToEn = (lang: string, k: string): string | null => {
    const arr = lang === 'kha' ? pack.khasi : pack.multilingual[lang];
    if (!arr) return null;
    for (const [enT, tgtT] of arr) {
      if (normKey(tgtT) === k) return enT;
    }
    return null;
  };

  if (sl === 'en') return lookupEnTo(tl, key);
  if (tl === 'en') return lookupToEn(sl, key);
  const mid = lookupToEn(sl, key);
  return mid ? lookupEnTo(tl, normKey(mid)) : null;
}

async function translateStandard(text: string, sl: string, tl: string): Promise<{ text: string; provider: string }> {
  const gtx = await googleGtxTranslate(text, sl, tl);
  if (gtx) return { text: gtx, provider: 'mobile_neural_online' };
  const mm = await myMemoryTranslate(text, sl, tl);
  if (mm) return { text: mm, provider: 'universal_free' };
  const offline = await lookupOfflinePair(text, sl, tl);
  if (offline) return { text: offline, provider: 'mobile_offline_tm' };
  return { text, provider: 'offline_fallback' };
}

export async function translateStandaloneMobile(
  rawText: string,
  sourceLanguage: string,
  targetLanguage: string,
  _style: TranslationStyle
): Promise<TranslationResponse> {
  const start = performance.now();
  const det =
    sourceLanguage === 'auto'
      ? detectMobileLanguage(rawText)
      : { lang: sourceLanguage.toLowerCase(), isTanglish: sourceLanguage.toLowerCase() === 'ta' && /[A-Za-z]{2,}/.test(rawText) };

  const sl = det.lang;
  const tl = targetLanguage.toLowerCase();

  if (sl === tl) {
    return {
      request_id: crypto.randomUUID ? crypto.randomUUID() : String(Date.now()),
      status: 'completed',
      detected_language: sl,
      target_language: targetLanguage,
      original_content: rawText,
      translated_content: rawText,
      processing_duration_ms: Math.round(performance.now() - start),
      provider: 'passthrough',
      metadata: { is_mixed: false, is_tanglish: det.isTanglish },
    };
  }

  let prepared = rawText;
  if (sl === 'ta' && det.isTanglish) {
    prepared = normalizeTanglishToTamil(rawText);
  } else if (sl === 'kha') {
    prepared = preprocessKhasiMobile(rawText);
  }

  let outText = rawText;
  let providerName = 'mobile_standalone';

  if (sl === 'kha' || tl === 'kha') {
    if (sl === 'kha' && tl === 'en') {
      outText = await translateKhasiMobile(prepared, 'kha->en');
      providerName = 'khasi_mobile_engine';
    } else if (tl === 'kha' && sl === 'en') {
      outText = await translateKhasiMobile(prepared, 'en->kha');
      providerName = 'khasi_mobile_engine';
    } else if (sl === 'kha') {
      const enMid = await translateKhasiMobile(prepared, 'kha->en');
      const pivoted = await translateStandard(enMid, 'en', tl);
      outText = pivoted.text;
      providerName = `khasi_mobile+${pivoted.provider}`;
    } else {
      const enMid = await translateStandard(prepared, sl, 'en');
      outText = await translateKhasiMobile(enMid.text, 'en->kha');
      providerName = `${enMid.provider}+khasi_mobile`;
    }
  } else {
    const res = await translateStandard(prepared, sl, tl);
    outText = res.text;
    providerName = res.provider;
  }

  return {
    request_id: crypto.randomUUID ? crypto.randomUUID() : String(Date.now()),
    status: 'completed',
    detected_language: sl,
    target_language: targetLanguage,
    original_content: rawText,
    translated_content: outText,
    processing_duration_ms: Math.round(performance.now() - start),
    provider: providerName,
    metadata: { is_mixed: false, is_tanglish: det.isTanglish },
  };
}
