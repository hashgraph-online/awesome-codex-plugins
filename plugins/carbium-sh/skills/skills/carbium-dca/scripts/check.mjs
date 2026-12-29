// The check the Carbium DCA page runs before a wallet signs (build c4f0d0456a2c).
// The DCA widget's logic with no DOM and no imports: exact amounts, the plan preview, and the check that decides
// whether the wallet is asked to sign. The widget never encodes an instruction; it only reads the ones the API built.

export const DCA_PROGRAM = 'dca1HQzdAnibwxoE7vMYdEmYhqggVUjADsB9YAXdDoi'
const COMPUTE_BUDGET = 'ComputeBudget111111111111111111111111111111'
const ATA_PROGRAM = 'ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL'
const SYSTEM_PROGRAM = '11111111111111111111111111111111'
const RENT_SYSVAR = 'SysvarRent111111111111111111111111111111111'
export const TOKEN_PROGRAM = 'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA'
export const TOKEN_2022 = 'TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb'
const MAX_FEE_BPS = 50 // the most an opening fee can be, whatever the API or the dex admin says
/** The most buys one DCA can hold, the program's own bound. */
export const MAX_CYCLES = 1_000_000
/** The dollar stables, the program's own six and the API's (services/src/dca.ts): USDC, USDT, PYUSD, USDG, USD1, USDS. */
export const STABLES = ['EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v', 'Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB', '2b1kV6DkPAnxd5ixfnxCpjxmKwqjjaYmCZfHsFu24GXo',
  '2u1tszSeqZ3qBWF3uNGPFc8TzMk2tdiwknnRMWGWjGWH', 'USD1ttGY1N17NEEHLmELoaybftRBUSErhqYiQzvEmuB', 'USDSwr9ApdHk5bvJKMjzff41FfuX8bSxdKcR81vTwcA']
/** The opening fee's rate for a pair: none when both ends are STABLES, else `rate`. */
export const openFeeBps = (inMint, outMint, rate) => STABLES.includes(inMint) && STABLES.includes(outMint) ? 0 : rate
const B58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'

export function b58(bytes) {
  let n = 0n
  for (const b of bytes) n = (n << 8n) | BigInt(b)
  let out = ''
  for (; n > 0n; n /= 58n) out = B58[Number(n % 58n)] + out
  for (const b of bytes) { if (b !== 0) break; out = '1' + out }
  return out
}
/** An address as its 32 bytes, or null when the text is not one. */
export function unb58(text) {
  let n = 0n
  for (const c of String(text)) { const i = B58.indexOf(c); if (i < 0) return null; n = n * 58n + BigInt(i) }
  const out = new Uint8Array(32)
  for (let i = 31; i >= 0; i--, n >>= 8n) out[i] = Number(n & 255n)
  return n === 0n && b58(out) === text ? out : null
}
export const fromB64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0))
export const toB64 = (bytes) => btoa(String.fromCharCode(...bytes))

/** A typed decimal as base units, or null when it is empty, zero, not a number or has more decimals than the mint. */
export function toBase(text, decimals) {
  const m = /^(\d*)(?:\.(\d*))?$/.exec(String(text).trim())
  if (!m || (!m[1] && !m[2]) || (m[2] ?? '').length > decimals) return null
  const n = BigInt((m[1] || '0') + (m[2] ?? '').padEnd(decimals, '0'))
  return n > 0n ? n : null
}
/** Base units as a decimal with no trailing zeros; right for a 0-decimal mint too. */
export function fromBase(raw, decimals) {
  const s = BigInt(raw).toString().padStart(decimals + 1, '0')
  const frac = decimals ? s.slice(-decimals).replace(/0+$/, '') : ''
  return s.slice(0, s.length - decimals) + (frac ? '.' + frac : '')
}
/**
 * The on-chain floor for a maximum price in whole input tokens per whole output token: output base units per 1e6 input
 * base units, floor(1e6 * 10^outDecimals / (price * 10^inDecimals)) on integers. The API's own formula, so both agree.
 */
export function minOutE6(maxPrice, inDecimals, outDecimals) {
  const m = /^(\d*)(?:\.(\d*))?$/.exec(String(maxPrice).trim())
  if (!m || (!m[1] && !m[2])) return null
  const frac = m[2] ?? '', n = BigInt((m[1] || '0') + frac)
  if (n === 0n) return null
  const floor = 10n ** BigInt(6 + outDecimals + frac.length) / (n * 10n ** BigInt(inDecimals))
  return floor > 0n ? floor : null
}

const isRate = (bps) => Number.isInteger(bps) && bps >= 0 && bps <= MAX_FEE_BPS // the floor is the program's own to hold: a lower rate harms no wallet, and the bytes must carry the rate shown
/** The opening fee rate a quote names, or null when it names none or one no opening is signed at (a whole number of bps, 0 to the cap). */
export const feeRate = (quote) => isRate(quote.feeBps) ? quote.feeBps : null
/** The opening fee on a whole schedule, rounded down; null when the rate is not one of those. */
const feeOf = (total, bps) => isRate(bps) ? total * BigInt(bps) / 10000n : null

/** What an open commits the wallet to: the total, the opening fee paid on top of it, and when the first and last buys run (unix seconds). */
export function plan({ amountPerCycle, cycles, intervalSecs, firstTs, feeBps }, now) {
  const first = firstTs > 0n ? firstTs : BigInt(now), total = amountPerCycle * BigInt(cycles)
  return { total, fee: feeOf(total, feeBps), first, last: first + BigInt(intervalSecs) * BigInt(cycles - 1) }
}

/**
 * A schedule's buys as squares, at most `cap` of them: each stands for an equal run of buys, so a short schedule gets one
 * square a buy and a long one keeps one row. 'full': every buy it stands for is done. 'now': it holds the next buy; there
 * is exactly one until the last buy is done. '' for the rest.
 */
export const squares = (total, done, cap = 25) => {
  const n = Math.max(0, Math.min(total, cap))
  return Array.from({ length: n }, (_, k) => Math.floor((k + 1) * total / n) <= done ? 'full' : Math.floor(k * total / n) <= done ? 'now' : '')
}
/** The square, of n, that holds buy number `cycle` (the first is 1). */
export const squareOf = (cycle, total, n) => Math.ceil(cycle * n / total) - 1

/** A serialized transaction, legacy or v0, as its parts. Throws on bytes that are not one. */
export function decode(bytes) {
  let o = 0
  const need = (n) => { if (o + n > bytes.length) throw new Error('the transaction is cut short'); const s = bytes.subarray(o, o + n); o += n; return s }
  // A length as the chain reads it: one to three bytes, the shortest form only. Anything else the chain refuses, and a
  // wallet that read it loosely would see another transaction than the one checked here.
  const u16 = () => {
    let v = 0
    for (let i = 0; i < 3; i++) {
      const b = need(1)[0]
      if (i > 0 && b === 0 || i === 2 && b > 3) break
      v |= (b & 0x7f) << 7 * i
      if (!(b & 0x80)) return v
    }
    throw new Error('the transaction holds a length the chain refuses')
  }
  const signatures = u16()
  need(signatures * 64)
  const start = o
  const versioned = (bytes[o] & 0x80) !== 0
  const version = versioned ? need(1)[0] & 0x7f : 'legacy'
  const [signers, signedReadonly, readonly] = need(3)
  const keys = Array.from({ length: u16() }, () => b58(need(32)))
  const blockhash = b58(need(32))
  // An account's role belongs to the whole message, not to one instruction: 's' a signer, 'w' writable.
  const role = (i) => i >= keys.length ? '?' : (i < signers ? 's' : '') + (i < signers - signedReadonly || i >= signers && i < keys.length - readonly ? 'w' : '')
  const instructions = Array.from({ length: u16() }, () => {
    const program = keys[need(1)[0]], at = need(u16())
    return { program, accounts: Array.from(at, (i) => keys[i] ?? null), roles: Array.from(at, role), data: need(u16()) } // a null account comes from a lookup table
  })
  const lookups = versioned ? u16() : 0
  for (let i = 0; i < lookups; i++) { need(32); need(u16()); need(u16()) }
  if (o !== bytes.length) throw new Error('the transaction has bytes after its end')
  return { version, signatures, signers, keys, blockhash, instructions, lookups, message: bytes.subarray(start) }
}

const view = (d) => new DataView(d.buffer, d.byteOffset, d.byteLength)
const u64 = (d, at) => view(d).getBigUint64(at, true)

// What a wallet may add before it signs. Wallets recompile the message, so the signed bytes are never the built ones:
// Phantom and others add a priority fee and guard instructions (Lighthouse assertions, which only read the accounts
// they name and can only make the transaction fail; its two memory instructions pay rent from the wallet and are not
// allowed). The guard program has no upgrade authority.
export const LIGHTHOUSE = 'L2TExMFKdjpN9kozasaurPirfHy9P8sbXoAN1qA3S95'
const MAX_UNITS = 1_400_000n
const ADDED = {
  [COMPUTE_BUDGET]: (ix) => !ix.accounts.length && (ix.data[0] === 2 && ix.data.length === 5 && view(ix.data).getUint32(1, true) >= 1 && view(ix.data).getUint32(1, true) <= Number(MAX_UNITS)
    || ix.data[0] === 3 && ix.data.length === 9 || ix.data[0] === 4 && ix.data.length === 5 && view(ix.data).getUint32(1, true) > 0), // a unit limit, a unit price, a loaded-data limit: never a heap request
  [LIGHTHOUSE]: (ix) => ix.data[0] >= 2 && ix.data[0] <= 17,
}
const sameIx = (x, y) => x.program === y.program && x.accounts.length === y.accounts.length && x.accounts.every((k, i) => k !== null && k === y.accounts[i] && x.roles[i] === y.roles[i])
  && x.data.length === y.data.length && x.data.every((v, i) => v === y.data[i])
/**
 * Reasons not to send what the wallet signed, each a clause that reads after "Not sent:", empty when the signed
 * transaction is the built one with nothing added but what ADDED names. Every built instruction must come back in
 * order with the same program, the same accounts in the same roles and the same data; the blockhash, the fee payer and
 * the one signer stay; no lookup table. An added instruction that made a built account writable changes that account's
 * role for the built instruction too, and so fails. The priority fee is held to ctx.maxPriorityLamports whoever set it.
 */
export function walletChanges(issued, signed, ctx) {
  let a, b
  try { a = decode(issued); b = decode(signed) } catch (e) { return [e.message] }
  const why = []
  if (b.version !== 0 || b.lookups || b.blockhash !== a.blockhash) why.push('the wallet rebuilt the transaction')
  if (b.signatures !== 1 || b.signers !== 1 || b.keys[0] !== ctx.wallet) why.push('the wallet added a signer or paid with another key')
  let n = 0
  for (const ix of b.instructions) {
    if (n < a.instructions.length && sameIx(ix, a.instructions[n])) n++
    else if (!ADDED[ix.program]?.(ix)) { why.push('the wallet changed or added an instruction the card did not check'); break }
  }
  if (n < a.instructions.length && !why.length) why.push('the wallet changed or dropped an instruction the card checked')
  const budget = (tag) => b.instructions.filter((ix) => ix.program === COMPUTE_BUDGET && ix.data[0] === tag)
  const [limits, prices, loads] = [budget(2), budget(3), budget(4)]
  // A price with no limit runs at the network's own default: 200,000 units for each instruction that is not a compute budget one, at most 1,400,000.
  const byDefault = BigInt(b.instructions.filter((ix) => ix.program !== COMPUTE_BUDGET).length) * 200_000n
  const units = limits[0]?.data.length === 5 ? BigInt(view(limits[0].data).getUint32(1, true)) : byDefault < MAX_UNITS ? byDefault : MAX_UNITS, price = prices[0]?.data.length === 9 ? u64(prices[0].data, 1) : 0n
  if (limits.length > 1 || prices.length > 1 || loads.length > 1 || (price * units + 999_999n) / 1_000_000n > BigInt(ctx.maxPriorityLamports)) why.push('the wallet set a priority fee over the card\'s cap')
  return why
}

const P = 2n ** 255n - 19n
const pow = (b, e) => { let r = 1n; for (b %= P; e > 0n; e >>= 1n, b = b * b % P) if (e & 1n) r = r * b % P; return r }
const D = (P - 121665n) * pow(121666n, P - 2n) % P
const ROOT = pow(2n, (P - 1n) / 4n), L = 2n ** 252n + 27742317777372353535851937790883648493n // a square root of -1; the order of the group signatures live in
const le = (bytes) => bytes.reduceRight((n, b) => n << 8n | BigInt(b), 0n)
/** The ed25519 point that 32 bytes, read as one number, name, or null when they name none: the low 255 bits are y, x^2 = (y^2 - 1) / (d y^2 + 1), and the top bit says which root. */
function point(n) {
  const y = n % 2n ** 255n, y2 = y * y % P, x2 = (y2 - 1n + P) * pow(D * y2 + 1n, P - 2n) % P
  let x = pow(x2, (P + 3n) / 8n)
  if (x * x % P !== x2) x = x * ROOT % P
  if (y >= P || x * x % P !== x2 || x === 0n && n >> 255n) return null
  if ((x & 1n) !== n >> 255n) x = P - x
  return [x, y, 1n, x * y % P]
}
const BASE = point(4n * pow(5n, P - 2n) % P)
/** The sum of two points as [X, Y, Z, T], x = X/Z, y = Y/Z, T = XY/Z; right for a point and itself too. */
function add([x1, y1, z1, t1], [x2, y2, z2, t2]) {
  const a = (y1 - x1) * (y2 - x2) % P, b = (y1 + x1) * (y2 + x2) % P, c = 2n * D * t1 % P * t2 % P, d = 2n * z1 * z2 % P
  const e = b - a, f = d - c, g = d + c, h = b + a
  return [e * f % P, g * h % P, f * g % P, e * h % P]
}
/** Whether a signature is this key's own over a message (Ed25519, RFC 8032). Worked out here because not every browser's WebCrypto knows Ed25519; its sha512 every one has. */
export async function verify(key, message, signature) {
  if (key.length !== 32 || signature.length !== 64) return false
  const A = point(le(key)), r = signature.subarray(0, 32), s = le(signature.subarray(32))
  if (!A || s >= L) return false
  const h = le(new Uint8Array(await crypto.subtle.digest('SHA-512', Uint8Array.from([...r, ...key, ...message])))) % L
  // s x BASE - h x A must be the point the signature opens with; both products are made in one walk over the bits.
  const minus = [P - A[0], A[1], 1n, P - A[3]], both = add(BASE, minus)
  let q = [0n, 1n, 1n, 0n]
  for (let i = 252n; i >= 0n; i--) {
    const x = s >> i & 1n, y = h >> i & 1n
    q = add(q, q)
    if (x | y) q = add(q, x & y ? both : x ? BASE : minus)
  }
  const z = pow(q[2], P - 2n), [x, y] = [q[0], q[1]].map((v) => (v * z % P + P) % P)
  return (y | (x & 1n) << 255n) === le(r)
}
/**
 * The key a built opening or update may hand the DCA to. With no signer in the API's answer it is the keeper the host
 * names. Else it is the signer made for that DCA alone, once the keeper's certificate says so: its signature over the
 * owner and the position the transaction itself acts for, and the signer's address. Null when it does not, and refusals
 * then passes no transaction that hands the DCA on.
 */
export async function keeperOf(bytes, signer, keeper) {
  if (signer === undefined || signer === null) return keeper
  try {
    const { accounts: [owner, position] } = decode(bytes).instructions.find((ix) => ix.program === DCA_PROGRAM)
    const vouched = Uint8Array.from([...new TextEncoder().encode('carbium-dca signer v1'), ...[owner, position, signer.address].flatMap((a) => [...unb58(a)])])
    return await verify(unb58(keeper), vouched, fromB64(signer.certificate)) ? signer.address : null
  } catch { return null } // what cannot be read vouches for nobody
}
/**
 * The associated token account of an owner for a mint, under that mint's own token program: the address the chain
 * derives (sha256 over the seeds, the first bump from 255 down that leaves the curve), or null when an address is not
 * one. The card derives it itself, so the fee account and the balance it reads are never an address the API named.
 */
export async function ataOf(owner, mint, program = TOKEN_PROGRAM) {
  const seeds = [owner, program, mint].map(unb58), tail = [unb58(ATA_PROGRAM), new TextEncoder().encode('ProgramDerivedAddress')]
  if (seeds.includes(null)) return null
  for (let bump = 255; bump >= 0; bump--) {
    const parts = [...seeds, Uint8Array.of(bump), ...tail], buf = new Uint8Array(parts.reduce((n, x) => n + x.length, 0))
    parts.reduce((at, x) => (buf.set(x, at), at + x.length), 0)
    const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', buf))
    if (!point(le(hash))) return b58(hash)
  }
  return null
}
/** The balance a token account's data holds, in base units; null when the data is not a token account. */
export const tokenAmount = (data) => data?.length >= 72 ? u64(data, 64) : null

// Token-2022 extensions that change nothing a DCA does, by the program's own type numbers: mint close authority,
// confidential transfer and its fee (the DCA moves the public balance), interest bearing and scaled amounts (display
// only), metadata, groups and their pointers.
const PLAIN = new Set([3, 4, 10, 16, 18, 19, 20, 21, 22, 23, 25])
/**
 * A mint account {owner, data} as the card needs it, or null when it is not a token mint. Decimals and the token
 * program come from here, never from a token list. {program, decimals, freeze, delegate, pause, refuse}: freeze,
 * delegate and pause say the issuer can freeze an account, move or burn any balance, or halt every transfer; refuse is
 * why a DCA cannot use the token at all (the API refuses the same mints). A transfer fee above zero, now or scheduled,
 * is one of them: what arrives would differ from what was quoted.
 * A Token-2022 mint is the classic 82 bytes, zeros to byte 165, the account type (1), then extensions as a 2-byte type,
 * a 2-byte length and a value.
 */
export function mintOf(account) {
  const d = account?.data, classic = account?.owner === TOKEN_PROGRAM
  if (!d || !(classic || account.owner === TOKEN_2022) || (classic ? d.length !== 82 : d.length !== 82 && (d.length < 166 || d.length === 355 || d[165] !== 1)) || d[45] !== 1) return null
  const m = { program: account.owner, decimals: d[44], freeze: view(d).getUint32(46, true) === 1, delegate: false, pause: false, refuse: null }
  for (let o = 166; o + 4 <= d.length;) {
    const type = view(d).getUint16(o, true), len = view(d).getUint16(o + 2, true), v = d.subarray(o + 4, o + 4 + len)
    if (type === 0) break
    if (v.length !== len) return null
    const key = (at) => v.subarray(at, at + 32).some((b) => b)
    if (type === 1 && len === 108) { if (view(v).getUint16(88, true) || view(v).getUint16(106, true)) m.refuse ??= 'it charges a transfer fee' } // the older rate and the newer
    else if (type === 6) { if (v[0] === 2) m.refuse ??= 'its new accounts start frozen' }
    else if (type === 9) m.refuse ??= 'it cannot be transferred'
    else if (type === 12) m.delegate = key(0)
    else if (type === 14) { if (key(32)) m.refuse ??= 'it runs a transfer hook' }
    else if (type === 26) { m.pause = true; if (v[32]) m.refuse ??= 'it is paused' }
    else if (!PLAIN.has(type)) m.refuse ??= 'it carries an extension the DCA does not know'
    o += 4 + len
  }
  return m
}

/**
 * The owner, the two mints, the key that may run it, the price floor, the slippage, what a close pays back to whom, and how many buys it holds and
 * has done, as stored in a position account, or null when the data is not one (228 bytes, tag 1). A pause or resume rewrites the floor and slippage together with the keeper, so the values
 * to keep are read from the chain by the host, never taken from the API that builds the transaction; the mints say
 * which token accounts a withdraw or a close may create.
 */
export function positionOf(data) {
  if (data?.length !== 228 || data[0] !== 1) return null
  const owed = data[2] & 2 ? 0n : u64(data, 220) // what this DCA's signer paid for its route accounts and a close pays back to it (the two fields mean something else for a Lulo position)
  const buys = (at, high) => view(data).getUint16(at, true) | high << 16 // byte 9 holds bits 16 to 19 of both counts, the total's in its low half: 0 on every DCA of 65,535 buys or fewer
  return { cyclesTotal: buys(12, data[9] & 15), cyclesDone: buys(14, data[9] >> 4), owner: b58(data.subarray(20, 52)), inMint: b58(data.subarray(52, 84)), outMint: b58(data.subarray(84, 116)), crank: b58(data.subarray(116, 148)),
    maxSlippageBps: view(data).getUint16(10, true), minOutE6: u64(data, 188),
    owed, payer: owed ? b58(data.subarray(148, 180)) : null }
}

/** The route accounts a close names for closing, after its 9 or 12 own accounts and who is paid back; [] for none. */
export function closeMiddles(bytes) {
  let tx
  try { tx = decode(bytes) } catch { return [] }
  const c = tx.instructions.find((ix) => ix.program === DCA_PROGRAM && ix.data.length === 1 && ix.data[0] === 3)
  return c ? c.accounts.slice((c.accounts.length >= 12 && c.accounts[9] === TOKEN_2022 ? 12 : 9) + 1) : []
}

export const WSOL = 'So11111111111111111111111111111111111111112'

/**
 * Reasons not to sign, each a clause that reads after "Not signed:", empty when the transaction does exactly what was
 * asked and nothing else.
 * kind 'open': want {amountPerCycle, cycles, intervalSecs, firstTs, minOutE6, maxSlippageBps, feeBps}, bigints for the u64s;
 * feeBps is the rate the card showed. The program takes the opening fee itself, at the rate written in the open (69
 * bytes, 15 accounts), which must be the rate shown, into the fee owner's account the open names; no transfer rides beside it.
 * An opening handed to a signer of its own (ctx.signer) puts one small SOL deposit on it, for the network fees of the
 * buys: exactly one transfer from the wallet to that key, at most 5,000 lamports a buy and 6,000,000 more (its rents and the spare fees of a long DCA, 5,593,025 at the rents of 2026-12-24).
 * kind 'withdraw': want {position, amount}. kind 'close': want {position, payer, owed, middles, agreed}: payer and owed
 * are whom the position records for its route accounts and what they paid (positionOf; with payer left out it is
 * ctx.keeper), middles the lamports in the empty token accounts
 * the close names (closeMiddles, read by the card). A close that names too few takes the difference from the wallet:
 * it passes only for the amount the user agreed to, asked with that amount.
 * kind 'update': want {position, paused, minOutE6, maxSlippageBps}; a paused DCA names its owner as the only key that may run it.
 * ctx {wallet, keeper, signer, feeOwner, feeAccount, wsolAccount, inMint, outMint, inProgram, outProgram, maxSlippageBps,
 * maxPriorityLamports}. The mints and their token programs are the card's own reads from the chain; keeper is what keeperOf makes of the one its host named and signer the API's answer it was made from; feeOwner is the card's constant; feeAccount is ataOf(feeOwner, inMint, inProgram) and wsolAccount is
 * ataOf(wallet, WSOL). A request may create the wallet's own token account for either mint. An open may also create at
 * most two accounts for the tokens its route passes through, each for another classic token and owned by the authority
 * the open itself names: the owner pays their rent once, at opening.
 * Paying with SOL, an open wraps it: one System transfer of exactly the schedule and the fee from the wallet
 * into its own wrapped-SOL account, a sync of that account (alone, or with the rent sysvar the API's builder names),
 * and its closing back to the wallet. Beside that and the deposit no lamports and
 * no other token instruction may ride along. A close with a Token-2022 side may first sweep that token's withheld fees
 * from the DCA's own two accounts back to its mint.
 * Addresses the program derives itself (position, authority, token accounts) are not re-derived here: the program
 * refuses any other account, so a wrong one can only fail, never move funds elsewhere.
 */
export function refusals(kind, bytes, want, ctx) {
  let tx
  try { tx = decode(bytes) } catch (e) { return [e.message] }
  const why = []
  if (tx.version !== 0) why.push('it is not a v0 transaction')
  if (tx.lookups) why.push('it uses a lookup table')
  if (tx.signers !== 1 || tx.keys[0] !== ctx.wallet) why.push('its only signer must be the connected wallet')
  if (ctx.keeper === null && (kind === 'open' || kind === 'update' && !want.paused)) why.push('Carbium does not vouch for the signer it names for this DCA') // said before what follows from it
  let limit = null, price = 0n
  const dca = [], mids = [], wraps = [], syncs = [], unwraps = [], sweeps = [], deposits = []
  const child = !!ctx.keeper && ctx.signer?.address === ctx.keeper // a signer of its own, vouched for by keeperOf
  const due = kind === 'open' && want.feeBps === openFeeBps(ctx.inMint, ctx.outMint, want.feeBps) ? feeOf(want.amountPerCycle * BigInt(want.cycles), want.feeBps) : null // the opening fee the card showed, none between two dollar stables
  const sol = ctx.inMint === WSOL // paid with SOL: an open wraps it, and what is left is unwrapped
  for (const ix of tx.instructions) {
    const d = ix.data
    if (ix.program === COMPUTE_BUDGET && d.length === 5 && d[0] === 2 && limit === null) limit = view(d).getUint32(1, true)
    else if (ix.program === COMPUTE_BUDGET && d.length === 9 && d[0] === 3 && price === 0n) price = u64(d, 1)
    else if (ix.program === ATA_PROGRAM && d.length === 1 && d[0] === 1) {
      const [payer, , owner, mint, system, program] = ix.accounts
      const paired = mint === ctx.inMint || mint === ctx.outMint, own = owner === ctx.wallet && paired
      const mid = kind === 'open' && !paired && mint !== WSOL && !mids.some((m) => m.accounts[3] === mint) // a token the route passes through; its owner is held to the open's authority below
      if (mid) mids.push(ix)
      if (payer !== ctx.wallet || !(own || mid) || ix.accounts.length !== 6 || system !== SYSTEM_PROGRAM || program !== (mint === ctx.inMint ? ctx.inProgram : mint === ctx.outMint ? ctx.outProgram : TOKEN_PROGRAM)) why.push('it creates a token account that is not the wallet\'s own for this pair')
    } else if (ix.program === DCA_PROGRAM && d.length) dca.push(ix)
    else if (kind === 'open' && child && ix.program === SYSTEM_PROGRAM && d.length === 12 && view(d).getUint32(0, true) === 2 && ix.accounts[1] === ctx.keeper) deposits.push(ix)
    else if (sol && ix.program === SYSTEM_PROGRAM && d.length === 12 && view(d).getUint32(0, true) === 2) wraps.push(ix)
    else if (sol && ix.program === TOKEN_PROGRAM && d.length === 1 && d[0] === 17) syncs.push(ix)
    else if (sol && ix.program === TOKEN_PROGRAM && d.length === 1 && d[0] === 9) unwraps.push(ix)
    else if (kind === 'close' && ix.program === TOKEN_2022 && d.length === 2 && d[0] === 26 && d[1] === 4) sweeps.push(ix)
    else why.push('it carries an instruction the DCA does not need')
  }
  if (price > 0n && (limit === null || price * BigInt(limit) / 1000000n > BigInt(ctx.maxPriorityLamports))) why.push('its priority fee is over the cap')
  const tags = dca.map((ix) => ix.data[0]).join(',')
  if (dca.some((ix) => ix.accounts[0] !== ctx.wallet)) why.push('it acts for another owner')
  const at = (ix) => tx.instructions.indexOf(ix), last = dca.length ? at(dca.at(-1)) : -1
  // What is left of the wrapped SOL goes back to the wallet and to nobody else, after the DCA's own instruction.
  if (unwraps.length > 1 || unwraps.some((ix) => ix.accounts.length !== 3 || ix.accounts[0] !== ctx.wsolAccount || ix.accounts[1] !== ctx.wallet || ix.accounts[2] !== ctx.wallet || at(ix) < last)) why.push('it closes a token account that is not the wallet\'s own wrapped SOL, or not back to the wallet')

  if (kind === 'open') {
    if (tags !== '1,5') return [...why, 'an open must be exactly one open and one keeper setting']
    const [open, set] = dca, o = open.data, s = set.data
    if (o.length !== 69 || open.accounts.length !== 15 || s.length !== 43 || set.accounts.length !== 2) return [...why, 'the open is not in the program\'s form']
    const slip = view(o).getUint16(3, true)
    if (o[2] !== 1 || o.subarray(35, 67).some((b) => b)) why.push('it turns on something other than a plain DCA')
    if (open.accounts[7] !== ctx.inMint || open.accounts[8] !== ctx.outMint) why.push('it is for another pair of tokens')
    if (u64(o, 11) !== want.amountPerCycle || (view(o).getUint16(5, true) | o[68] << 16) !== want.cycles) why.push('the amount or the number of buys differs from what you entered')
    if (view(o).getUint32(7, true) !== want.intervalSecs || view(o).getBigInt64(27, true) !== want.firstTs) why.push('the schedule differs from what you entered')
    if (u64(o, 19) !== want.minOutE6 || u64(s, 33) !== want.minOutE6) why.push('the price limit differs from what you entered') // 0, no limit, only when none was entered
    if (slip !== want.maxSlippageBps || slip > ctx.maxSlippageBps || view(s).getUint16(41, true) !== slip) why.push('the slippage differs from what you entered')
    if (set.accounts[1] !== open.accounts[1]) why.push('the keeper setting is for another position')
    if (b58(s.subarray(1, 33)) !== ctx.keeper) why.push('it hands the DCA to a key that is not the Carbium keeper')
    const put = deposits[0] && u64(deposits[0].data, 4)
    if (child && !(deposits.length === 1 && deposits[0].accounts.length === 2 && deposits[0].accounts[0] === ctx.wallet && put > 0n && put <= 5_000n * BigInt(want.cycles) + 6_000_000n)) why.push('it does not put one small SOL deposit on the signer of this DCA')
    if (put > want.deposit) why.push('the deposit is more than the one shown') // where the page shows one
    if (mids.length > 2 || mids.some((m) => m.accounts[2] !== open.accounts[2])) why.push('it creates a token account that is not this DCA\'s own for its route')
    if (due === null) why.push('the fee rate is missing or out of range')
    else {
      // The program takes the fee itself, at the rate written in the open, into the fee owner's own account: the rate is the one shown.
      if (o[67] !== want.feeBps || open.accounts[13] !== ctx.feeOwner || open.accounts[14] !== ctx.feeAccount) why.push('the fee differs from the one shown')
      if (open.accounts[9] !== ctx.inProgram || open.accounts[12] !== ctx.outProgram) why.push('it names a token program that is not the token\'s own')
      // Paid with SOL: exactly the schedule and the fee leave the wallet, into its own wrapped-SOL account, before the open.
      const [w] = wraps, [y] = syncs
      if (sol && !(wraps.length === 1 && syncs.length === 1 && w.accounts.length === 2 && w.accounts[0] === ctx.wallet && w.accounts[1] === ctx.wsolAccount && u64(w.data, 4) === want.amountPerCycle * BigInt(want.cycles) + due
        && y.accounts[0] === ctx.wsolAccount && (y.accounts.length === 1 || y.accounts.length === 2 && y.accounts[1] === RENT_SYSVAR) && at(w) < at(y) && at(y) < at(open))) why.push('the SOL it wraps is not the total and the fee, into the wallet\'s own account')
    }
  } else if (wraps.length || syncs.length) why.push('it carries an instruction the DCA does not need') // only an opening wraps SOL
  else if (kind === 'update') {
    if (tags !== '5' || dca[0].data.length !== 43 || dca[0].accounts.length !== 2 || unwraps.length) return [...why, 'an update must be exactly one keeper setting']
    const s = dca[0].data, slip = view(s).getUint16(41, true)
    if (dca[0].accounts[1] !== want.position) why.push('it is for another position')
    if (b58(s.subarray(1, 33)) !== (want.paused ? ctx.wallet : ctx.keeper)) why.push('it hands the DCA to a key that is not the Carbium keeper')
    if (u64(s, 33) !== want.minOutE6) why.push('the price limit differs from the one this DCA has')
    if (slip !== want.maxSlippageBps || slip > ctx.maxSlippageBps) why.push('the slippage differs from the one this DCA has')
  } else if (kind === 'withdraw') {
    // 6 accounts, 7 for a Token-2022 token paid with (its mint), and no more: nothing is handed on to a token's own program.
    const w = dca[0], n = w?.accounts.length
    if (tags !== '4' || w.data.length !== 9 || !(n === 6 || n === 7 && ctx.inProgram === TOKEN_2022 && w.accounts[6] === ctx.inMint)) return [...why, 'a withdraw must be exactly one withdraw']
    if (w.accounts[1] !== want.position) why.push('it is for another position')
    if (u64(w.data, 1) !== want.amount) why.push('the amount differs from what you entered')
  } else if (kind === 'close') {
    // 9 accounts, 12 with a Token-2022 side (that program and the two mints), then the route accounts whose rent returns: who paid for them (the wallet, or the key the position records) and up to 8 of them.
    const c = dca[0], t22 = ctx.inProgram === TOKEN_2022 || ctx.outProgram === TOKEN_2022, head = c && c.accounts.length >= 12 && c.accounts[9] === TOKEN_2022 ? 12 : 9
    const tail = c ? c.accounts.slice(head) : [], payer = want.payer === undefined ? ctx.keeper : want.payer
    if (tags !== '3' || c.data.length !== 1 || c.accounts.length < 9 || (head === 12 && !(t22 && c.accounts[10] === ctx.inMint && c.accounts[11] === ctx.outMint))
      || tail.length > 9 || (tail.length && tail[0] !== ctx.wallet && tail[0] !== payer) || tail.slice(1).some((m, i, all) => all.indexOf(m) !== i || m === tail[0] || c.accounts.indexOf(m) < head)) return [...why, 'a close must be exactly one close']
    if (c.accounts[1] !== want.position) why.push('it is for another position')
    if ((want.owed ?? 0n) - (want.middles ?? 0n) > (want.agreed ?? 0n)) why.push('it leaves route accounts open and pays for them from your wallet')
    // A sweep of withheld fees touches only the DCA's own two accounts and a Token-2022 mint of this pair, before the close.
    if (sweeps.length > 2 || sweeps.some((x) => x.accounts.length !== 2 || !(x.accounts[0] === ctx.inMint && ctx.inProgram === TOKEN_2022 && x.accounts[1] === c.accounts[3] || x.accounts[0] === ctx.outMint && ctx.outProgram === TOKEN_2022 && x.accounts[1] === c.accounts[4]) || at(x) > at(c))) why.push('it carries an instruction the DCA does not need')
  } else why.push('unknown request')
  return why
}
