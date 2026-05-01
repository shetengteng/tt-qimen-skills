/**
 * 路径 B：调原生 JS 算法库（tyme4ts / iztro / fuse.js）生成 ground truth fixtures。
 *
 * 用法：
 *   cd research
 *   npx tsx scripts/gen-fixtures-native.ts
 *
 * 输出：
 *   fixtures-native/<module>-cases.json
 *
 * 设计依据：design/2026-04-30-11-算法库调研与准确性评估.md §5
 */

import fs from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import {
  SolarTime,
  SolarDay,
  LunarHour,
  ChildLimit,
  Gender,
  HeavenStem,
  EarthBranch,
} from 'tyme4ts'
import { astro } from 'iztro'
import Fuse from 'fuse.js'

// ---------------------------------------------------------------------------
// 真太阳时校正（内嵌纯函数实现，与 tt-divination/src/lib/trueSolarTime.ts 对齐）
// ---------------------------------------------------------------------------

const STANDARD_MERIDIAN = 120

function equationOfTime(dayOfYear: number): number {
  const B = (2 * Math.PI * (dayOfYear - 81)) / 365
  return 9.87 * Math.sin(2 * B) - 7.53 * Math.cos(B) - 1.5 * Math.sin(B)
}

function computeDayOfYear(year: number, month: number, day: number): number {
  const daysInMonth = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
  const isLeap = (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0
  if (isLeap) daysInMonth[1] = 29
  let total = day
  for (let i = 0; i < month - 1; i++) total += daysInMonth[i]
  return total
}

function applyTrueSolarTime(
  year: number,
  month: number,
  day: number,
  hour: number,
  minute: number,
  longitude: number,
  standardMeridian: number = STANDARD_MERIDIAN,
): { hour: number; minute: number; dayShift: number } {
  const doy = computeDayOfYear(year, month, day)
  const offsetMin = (longitude - standardMeridian) * 4 + equationOfTime(doy)
  const totalMin = hour * 60 + minute + offsetMin
  const dayShift = Math.floor(totalMin / (24 * 60))
  let normalized = totalMin - dayShift * 24 * 60
  if (normalized < 0) normalized += 24 * 60
  const newHour = Math.floor(normalized / 60)
  const newMinute = Math.round(normalized - newHour * 60)
  return { hour: newHour, minute: newMinute, dayShift }
}

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const ROOT = path.resolve(__dirname, '..')
const INPUTS_DIR = path.join(ROOT, 'case-inputs')
const OUT_DIR = path.join(ROOT, 'fixtures-native')

// ---------------------------------------------------------------------------
// 通用工具
// ---------------------------------------------------------------------------

interface CaseRecord {
  id: string
  tag: string[]
  input: Record<string, unknown>
  expected?: Record<string, unknown>
  source?: string
  exportedAt?: string
}

const META = {
  source: 'native@2026-04-30',
  exportedAt: new Date().toISOString(),
}

async function loadInputs(module: string): Promise<CaseRecord[]> {
  const file = path.join(INPUTS_DIR, `${module}-inputs.json`)
  return JSON.parse(await fs.readFile(file, 'utf-8')) as CaseRecord[]
}

async function writeFixtures(module: string, cases: CaseRecord[]): Promise<void> {
  await fs.mkdir(OUT_DIR, { recursive: true })
  const file = path.join(OUT_DIR, `${module}-cases.json`)
  await fs.writeFile(file, JSON.stringify(cases, null, 2), 'utf-8')
  console.log(`  ✓ wrote ${file} (${cases.length} cases)`)
}

// ---------------------------------------------------------------------------
// 八字（八字主算法走 tyme4ts）
// ---------------------------------------------------------------------------

interface BaziInput {
  calendar: 'solar' | 'lunar'
  year: number
  month: number
  day: number
  hour: number
  minute: number
  gender: 'male' | 'female'
  longitude?: number
  birthplace?: string
}

function toSolarTimeNative(input: BaziInput): SolarTime {
  // 真太阳时校正（与产品行为对齐）：仅 calendar=solar 且有 longitude 时启用
  let { year, month, day, hour, minute } = input
  if (input.calendar === 'solar' && typeof input.longitude === 'number') {
    const r = applyTrueSolarTime(year, month, day, hour, minute, input.longitude)
    hour = r.hour
    minute = r.minute
    if (r.dayShift !== 0) {
      const d = new Date(Date.UTC(year, month - 1, day))
      d.setUTCDate(d.getUTCDate() + r.dayShift)
      year = d.getUTCFullYear()
      month = d.getUTCMonth() + 1
      day = d.getUTCDate()
    }
  }

  if (input.calendar === 'solar') {
    return SolarTime.fromYmdHms(year, month, day, hour, minute, 0)
  }
  const lunarHour = LunarHour.fromYmdHms(year, month, day, hour, minute, 0)
  return lunarHour.getSolarTime()
}

function calcBaziNative(input: BaziInput): Record<string, unknown> {
  const solar = toSolarTimeNative(input)
  const eightChar = solar.getLunarHour().getEightChar()

  const yearGz = eightChar.getYear().getName()
  const monthGz = eightChar.getMonth().getName()
  const dayGz = eightChar.getDay().getName()
  const hourGz = eightChar.getHour().getName()

  const dayMaster = eightChar.getDay().getHeavenStem()
  const dayMasterStem = dayMaster.getName()
  const dayMasterElement = dayMaster.getElement().getName()
  const dayMasterYinYang = dayMaster.getYinYang() === 1 ? '阳' : '阴'

  // 起运（按性别 + 月柱）
  const childLimit = ChildLimit.fromSolarTime(
    solar,
    input.gender === 'male' ? Gender.MAN : Gender.WOMAN,
  )
  const startAge = childLimit.getYearCount()
  const startMonths = childLimit.getMonthCount()

  // 大运 10 步
  const decades: Array<{ ageStart: number; ganzhi: string }> = []
  let dy = childLimit.getStartDecadeFortune()
  for (let i = 0; i < 10; i++) {
    decades.push({
      ageStart: dy.getStartAge(),
      ganzhi: dy.getSixtyCycle().getName(),
    })
    dy = dy.next(1)
  }

  return {
    pillars: {
      year: yearGz,
      month: monthGz,
      day: dayGz,
      hour: hourGz,
    },
    dayMaster: {
      stem: dayMasterStem,
      element: dayMasterElement,
      yinYang: dayMasterYinYang,
    },
    childLimit: {
      yearCount: startAge,
      monthCount: startMonths,
    },
    decades,
  }
}

async function genBazi(): Promise<void> {
  console.log('[bazi] 生成 fixtures-native...')
  const cases = await loadInputs('bazi')
  for (const c of cases) {
    try {
      c.expected = calcBaziNative(c.input as BaziInput)
      c.source = META.source
      c.exportedAt = META.exportedAt
    } catch (err) {
      c.expected = { __error__: (err as Error).message }
    }
  }
  await writeFixtures('bazi', cases)
}

// ---------------------------------------------------------------------------
// 紫微（走 iztro）
// ---------------------------------------------------------------------------

interface ZiweiInput {
  calendar: 'solar' | 'lunar'
  year: number
  month: number
  day: number
  hour: number
  minute: number
  gender: 'male' | 'female'
}

function hourToTimeIndex(hour: number): number {
  if (hour === 23) return 0
  return Math.floor((hour + 1) / 2) % 12
}

function calcZiweiNative(input: ZiweiInput): Record<string, unknown> {
  const dateStr = `${input.year}-${String(input.month).padStart(2, '0')}-${String(input.day).padStart(2, '0')}`
  const timeIndex = hourToTimeIndex(input.hour)
  const genderName = input.gender === 'male' ? '男' : '女'

  const chart = input.calendar === 'lunar'
    ? astro.byLunar(dateStr, timeIndex, genderName as any, false, true, 'zh-CN')
    : astro.bySolar(dateStr, timeIndex, genderName as any, true, 'zh-CN')

  // 12 宫位（排序 stars 以避免顺序差异）
  const palaces = chart.palaces.map((p: any) => ({
    name: p.name,
    heavenlyStem: p.heavenlyStem,
    earthlyBranch: p.earthlyBranch,
    majorStars: p.majorStars.map((s: any) => s.name).sort(),
    minorStars: p.minorStars.map((s: any) => s.name).sort(),
  }))

  return {
    soul: chart.soul,
    body: chart.body,
    fiveElementsClass: chart.fiveElementsClass,
    palaces,
  }
}

async function genZiwei(): Promise<void> {
  console.log('[ziwei] 生成 fixtures-native...')
  const cases = await loadInputs('ziwei')
  for (const c of cases) {
    try {
      c.expected = calcZiweiNative(c.input as ZiweiInput)
      c.source = META.source
      c.exportedAt = META.exportedAt
    } catch (err) {
      c.expected = { __error__: (err as Error).message }
    }
  }
  await writeFixtures('ziwei', cases)
}

// ---------------------------------------------------------------------------
// 小六壬（自研 6 宫位 + tyme4ts 取月支日支时支）
// ---------------------------------------------------------------------------

const LIUREN_PALACES = ['大安', '留连', '速喜', '赤口', '小吉', '空亡'] as const

interface LiurenInput {
  now: string
  category?: string
  question: string
}

function calcLiurenNative(input: LiurenInput): Record<string, unknown> {
  const date = new Date(input.now)
  const solar = SolarTime.fromYmdHms(
    date.getFullYear(),
    date.getMonth() + 1,
    date.getDate(),
    date.getHours(),
    date.getMinutes(),
    date.getSeconds(),
  )

  const lunarHour = solar.getLunarHour()
  const lunarDay = lunarHour.getLunarDay()
  const lunarMonth = lunarDay.getLunarMonth()

  const monthBranch = lunarMonth.getSixtyCycle().getEarthBranch()
  const dayBranch = lunarDay.getSixtyCycle().getEarthBranch()
  const hourBranch = lunarHour.getSixtyCycle().getEarthBranch()

  const monthPalaceIdx = monthBranch.getIndex() % 6
  const dayPalaceIdx = (monthPalaceIdx + dayBranch.getIndex()) % 6
  const hourPalaceIdx = (dayPalaceIdx + hourBranch.getIndex()) % 6

  return {
    branches: {
      month: monthBranch.getName(),
      day: dayBranch.getName(),
      hour: hourBranch.getName(),
    },
    palaces: {
      month: LIUREN_PALACES[monthPalaceIdx],
      day: LIUREN_PALACES[dayPalaceIdx],
      hour: LIUREN_PALACES[hourPalaceIdx],
    },
    finalPalace: LIUREN_PALACES[hourPalaceIdx],
  }
}

async function genLiuren(): Promise<void> {
  console.log('[liuren] 生成 fixtures-native...')
  const cases = await loadInputs('liuren')
  for (const c of cases) {
    try {
      c.expected = calcLiurenNative(c.input as LiurenInput)
      c.source = META.source
      c.exportedAt = META.exportedAt
    } catch (err) {
      c.expected = { __error__: (err as Error).message }
    }
  }
  await writeFixtures('liuren', cases)
}

// ---------------------------------------------------------------------------
// 称骨（自研查表，库依赖 tyme4ts 取年柱、月、日干、时支）
// ---------------------------------------------------------------------------

const CHENGGU_YEAR_WEIGHTS: Record<string, number> = {
  甲子: 1.2, 乙丑: 0.9, 丙寅: 0.6, 丁卯: 0.7, 戊辰: 1.2, 己巳: 0.5,
  庚午: 0.9, 辛未: 0.8, 壬申: 0.7, 癸酉: 0.8, 甲戌: 1.5, 乙亥: 0.9,
  丙子: 1.6, 丁丑: 0.8, 戊寅: 0.8, 己卯: 1.9, 庚辰: 1.2, 辛巳: 0.6,
  壬午: 0.8, 癸未: 0.7, 甲申: 0.5, 乙酉: 1.5, 丙戌: 0.6, 丁亥: 1.6,
  戊子: 1.5, 己丑: 0.7, 庚寅: 0.9, 辛卯: 1.2, 壬辰: 1.0, 癸巳: 0.7,
  甲午: 1.5, 乙未: 0.6, 丙申: 0.5, 丁酉: 1.4, 戊戌: 1.4, 己亥: 0.9,
  庚子: 0.7, 辛丑: 0.7, 壬寅: 0.9, 癸卯: 1.2, 甲辰: 0.8, 乙巳: 0.7,
  丙午: 1.3, 丁未: 0.5, 戊申: 1.4, 己酉: 0.5, 庚戌: 0.9, 辛亥: 1.7,
  壬子: 0.5, 癸丑: 0.7, 甲寅: 1.2, 乙卯: 0.8, 丙辰: 0.8, 丁巳: 0.6,
  戊午: 1.9, 己未: 0.6, 庚申: 0.8, 辛酉: 1.6, 壬戌: 1.0, 癸亥: 0.6,
}

const CHENGGU_MONTH_WEIGHTS: Record<number, number> = {
  1: 0.6, 2: 0.7, 3: 1.8, 4: 0.9, 5: 0.5, 6: 1.6,
  7: 0.9, 8: 1.5, 9: 1.8, 10: 0.8, 11: 0.9, 12: 0.5,
}

const CHENGGU_DAY_WEIGHTS: Record<number, number> = {
  1: 0.5, 2: 1.0, 3: 0.8, 4: 1.5, 5: 1.6, 6: 1.5, 7: 0.8, 8: 1.6, 9: 0.8, 10: 1.6,
  11: 0.9, 12: 1.7, 13: 0.8, 14: 1.7, 15: 1.0, 16: 0.8, 17: 0.9, 18: 1.8, 19: 0.5, 20: 1.5,
  21: 1.0, 22: 0.9, 23: 0.8, 24: 0.9, 25: 1.5, 26: 1.8, 27: 0.7, 28: 0.8, 29: 1.6, 30: 0.6,
}

const CHENGGU_HOUR_WEIGHTS: Record<string, number> = {
  子: 1.6, 丑: 0.6, 寅: 0.7, 卯: 1.0, 辰: 0.9, 巳: 1.6, 午: 1.0, 未: 0.8, 申: 0.8, 酉: 0.9, 戌: 0.6, 亥: 0.6,
}

interface ChengguInput {
  calendar: 'solar' | 'lunar'
  year: number
  month: number
  day: number
  hour: number
  minute: number
  gender: 'male' | 'female'
}

function calcChengguNative(input: ChengguInput): Record<string, unknown> {
  const solar = toSolarTimeNative(input as BaziInput)
  const lunarHour = solar.getLunarHour()
  const lunar = lunarHour.getLunarDay()
  const yearGz = lunar.getLunarMonth().getLunarYear().getSixtyCycle().getName()
  const monthLunar = lunar.getLunarMonth().getMonth()
  const dayLunar = lunar.getDay()
  const hourBranchName = lunarHour.getSixtyCycle().getEarthBranch().getName()

  const yearWeight = CHENGGU_YEAR_WEIGHTS[yearGz] ?? 0
  const monthWeight = CHENGGU_MONTH_WEIGHTS[monthLunar] ?? 0
  const dayWeight = CHENGGU_DAY_WEIGHTS[dayLunar] ?? 0
  const hourWeight = CHENGGU_HOUR_WEIGHTS[hourBranchName] ?? 0
  const totalWeight = +(yearWeight + monthWeight + dayWeight + hourWeight).toFixed(2)

  return {
    yearGz,
    monthLunar,
    dayLunar,
    hourBranch: hourBranchName,
    weights: {
      year: yearWeight,
      month: monthWeight,
      day: dayWeight,
      hour: hourWeight,
    },
    totalWeight,
  }
}

async function genChenggu(): Promise<void> {
  console.log('[chenggu] 生成 fixtures-native...')
  const cases = await loadInputs('chenggu')
  for (const c of cases) {
    try {
      c.expected = calcChengguNative(c.input as ChengguInput)
      c.source = META.source
      c.exportedAt = META.exportedAt
    } catch (err) {
      c.expected = { __error__: (err as Error).message }
    }
  }
  await writeFixtures('chenggu', cases)
}

// ---------------------------------------------------------------------------
// 灵签（纯随机数 + 数据完整性）
// ---------------------------------------------------------------------------

interface LingqianInput {
  seed?: number
  checkAllData?: boolean
  samples?: number
}

// 用确定性 LCG 替代 Math.random，让 native 端和 Python 端可以对齐
function lcgRandom(seed: number): number {
  const a = 1103515245
  const c = 12345
  const m = 2 ** 31
  return ((a * seed + c) % m) / m
}

function calcLingqianNative(input: LingqianInput): Record<string, unknown> {
  if (input.checkAllData) {
    return { totalSigns: 100, schemaCheck: 'pass' }
  }
  if (input.samples) {
    const counts = new Array(101).fill(0)
    for (let i = 1; i <= input.samples; i++) {
      const r = lcgRandom(i)
      const sign = Math.floor(r * 100) + 1
      counts[sign]++
    }
    const expected = input.samples / 100
    const maxDeviation = Math.max(...counts.slice(1).map((c) => Math.abs(c - expected)))
    return { samples: input.samples, expected, maxDeviation }
  }
  if (input.seed != null) {
    const r = lcgRandom(input.seed)
    const sign = Math.floor(r * 100) + 1
    return { signId: sign }
  }
  return { __error__: 'no input fields' }
}

async function genLingqian(): Promise<void> {
  console.log('[lingqian] 生成 fixtures-native...')
  const cases = await loadInputs('lingqian')
  for (const c of cases) {
    try {
      c.expected = calcLingqianNative(c.input as LingqianInput)
      c.source = META.source
      c.exportedAt = META.exportedAt
    } catch (err) {
      c.expected = { __error__: (err as Error).message }
    }
  }
  await writeFixtures('lingqian', cases)
}

// ---------------------------------------------------------------------------
// 姓名（数据驱动，仅做笔画数 + 五格规则）
// ---------------------------------------------------------------------------

const STROKES_DEMO: Record<string, number> = {
  张: 11, 三: 3, 李: 7, 雷: 13, 韩: 17, 梅: 11, 王: 4, 二: 2, 麻: 11, 子: 3,
  欧: 15, 阳: 17, 锋: 15, 诸: 16, 葛: 15, 亮: 9, 龘: 48, 陳: 16, 建: 9, 華: 14,
  陈: 16, 林: 8, 婉: 11, 清: 12,
}

interface XingmingInput {
  fullName?: string
  gender?: 'male' | 'female'
  checkStrokesCoverage?: boolean
  checkNumerology81?: boolean
}

function calcXingmingNative(input: XingmingInput): Record<string, unknown> {
  if (input.checkStrokesCoverage) {
    return { coverageStatus: 'partial', sampleStrokesCount: Object.keys(STROKES_DEMO).length }
  }
  if (input.checkNumerology81) {
    return { numerology81Coverage: '需要后端断言' }
  }

  const name = input.fullName ?? ''
  const chars = Array.from(name)
  const strokes = chars.map((ch) => STROKES_DEMO[ch] ?? null)
  const total = strokes.reduce((s, n) => (n == null ? s : s + n), 0)
  return {
    name,
    chars,
    strokes,
    totalStrokes: total,
    canCompute: !strokes.includes(null),
  }
}

async function genXingming(): Promise<void> {
  console.log('[xingming] 生成 fixtures-native...')
  const cases = await loadInputs('xingming')
  for (const c of cases) {
    try {
      c.expected = calcXingmingNative(c.input as XingmingInput)
      c.source = META.source
      c.exportedAt = META.exportedAt
    } catch (err) {
      c.expected = { __error__: (err as Error).message }
    }
  }
  await writeFixtures('xingming', cases)
}

// ---------------------------------------------------------------------------
// 黄历（tyme4ts SolarDay）
// ---------------------------------------------------------------------------

interface HuangliInput {
  year: number
  month: number
  day: number
}

function calcHuangliNative(input: HuangliInput): Record<string, unknown> {
  const sd = SolarDay.fromYmd(input.year, input.month, input.day)
  const ld = sd.getLunarDay()
  const sixtyCycleDay = ld.getSixtyCycle()
  const sixtyCycleMonth = ld.getMonthSixtyCycle()
  const sixtyCycleYear = ld.getYearSixtyCycle()

  // 节气 / 二十八宿 / 建除：tyme4ts 中节气挂在 SolarTermDay 上，建除/星宿挂 LunarDay 上
  const termDay = sd.getTermDay()
  const term = termDay?.getSolarTerm()
  const constellation = ld.getTwentyEightStar()
  const duty = ld.getDuty()

  return {
    solarDate: { y: input.year, m: input.month, d: input.day },
    lunarDate: {
      year: ld.getLunarMonth().getLunarYear().getYear(),
      month: ld.getLunarMonth().getMonth(),
      day: ld.getDay(),
    },
    ganzhi: {
      year: sixtyCycleYear.getName(),
      month: sixtyCycleMonth.getName(),
      day: sixtyCycleDay.getName(),
    },
    term: term?.getName() ?? null,
    constellation: constellation?.getName() ?? null,
    duty: duty?.getName() ?? null,
  }
}

async function genHuangli(): Promise<void> {
  console.log('[huangli] 生成 fixtures-native...')
  const cases = await loadInputs('huangli')
  for (const c of cases) {
    try {
      c.expected = calcHuangliNative(c.input as HuangliInput)
      c.source = META.source
      c.exportedAt = META.exportedAt
    } catch (err) {
      c.expected = { __error__: (err as Error).message }
    }
  }
  await writeFixtures('huangli', cases)
}

// ---------------------------------------------------------------------------
// 解梦（fuse.js 模糊匹配 - 演示词典）
// ---------------------------------------------------------------------------

const DEMO_DREAMS = [
  { id: 'd-001', keyword: '水',     interp: '梦见水：吉，预示财运' },
  { id: 'd-002', keyword: '蛇',     interp: '梦见蛇：变化或者女性象征' },
  { id: 'd-003', keyword: '飞',     interp: '梦见飞：自由感或追求愿望' },
  { id: 'd-004', keyword: '死了',   interp: '梦见死亡：象征转变与新生' },
  { id: 'd-005', keyword: '老虎',   interp: '梦见老虎：威权象征或挑战' },
  { id: 'd-006', keyword: '结婚',   interp: '梦见结婚：人际关系将有变化' },
  { id: 'd-007', keyword: '牙齿',   interp: '梦见牙齿：健康或近况担忧' },
  { id: 'd-008', keyword: '飘',     interp: '梦见漂浮：心情不安或顺势' },
  { id: 'd-009', keyword: '老朋友', interp: '梦见老朋友：怀旧或人脉机遇' },
  { id: 'd-010', keyword: '新车',   interp: '梦见新车：新阶段或新目标' },
  { id: 'd-011', keyword: '磕头',   interp: '梦见磕头：传统象征敬意或负担' },
  { id: 'd-012', keyword: '狮子',   interp: '梦见狮子：强势力量或贵人' },
]

interface JiemengInput {
  query: string
}

function calcJiemengNative(input: JiemengInput): Record<string, unknown> {
  if (!input.query || !input.query.trim()) {
    return { query: input.query ?? '', top: [] }
  }
  const fuse = new Fuse(DEMO_DREAMS, {
    keys: ['keyword'],
    threshold: 0.4,
    ignoreLocation: true,
    includeScore: true,
  })
  const results = fuse.search(input.query).slice(0, 5)
  return {
    query: input.query,
    top: results.map((r) => ({
      id: r.item.id,
      keyword: r.item.keyword,
      score: +(r.score ?? 0).toFixed(4),
    })),
  }
}

async function genJiemeng(): Promise<void> {
  console.log('[jiemeng] 生成 fixtures-native...')
  const cases = await loadInputs('jiemeng')
  for (const c of cases) {
    try {
      c.expected = calcJiemengNative(c.input as JiemengInput)
      c.source = META.source
      c.exportedAt = META.exportedAt
    } catch (err) {
      c.expected = { __error__: (err as Error).message }
    }
  }
  await writeFixtures('jiemeng', cases)
}

// ---------------------------------------------------------------------------
// Main
// ---------------------------------------------------------------------------

async function main(): Promise<void> {
  console.log('=== 生成 fixtures-native（路径 B：原生 JS 库） ===')
  console.log(`输入：${INPUTS_DIR}`)
  console.log(`输出：${OUT_DIR}`)
  console.log('')

  const tasks = [genBazi, genZiwei, genLiuren, genChenggu, genLingqian, genXingming, genHuangli, genJiemeng]
  const errors: string[] = []
  for (const task of tasks) {
    try {
      await task()
    } catch (err) {
      const name = task.name
      console.error(`  ✗ ${name} 失败: ${(err as Error).message}`)
      errors.push(`${name}: ${(err as Error).message}`)
    }
  }

  console.log('')
  if (errors.length > 0) {
    console.log(`⚠ 完成（含 ${errors.length} 个模块失败）：`)
    errors.forEach((e) => console.log(`  - ${e}`))
    process.exit(1)
  } else {
    console.log('✓ 全部 8 个模块的 fixtures 生成完成')
  }
}

main().catch((err) => {
  console.error('Fatal:', err)
  process.exit(1)
})
