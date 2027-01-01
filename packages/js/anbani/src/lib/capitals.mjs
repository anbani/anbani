/**
 * Capitals for the two-case scripts: sentence starts and names, by rules over a name pack loaded separately.
 * Nothing here runs unless a pack is given; `convert` without one behaves as before.
 */
const GEO = "ა-ჿᲐ-Ჿ";
const TOKEN = new RegExp(`[${GEO}]+(?:-[${GEO}]+)*|(?:(?![${GEO}])[\\p{L}\\p{N}])+`, "gu");
const IS_GEO = new RegExp(`^[${GEO}]`);
const VOWELS = "აეიოუ";
const set = (words) => new Set(words.split(" "));
const list = (words) => words.split(" ");

const upper = (c) => ((c >= "ა" && c <= "ჺ") || (c >= "ჽ" && c <= "ჿ") ? String.fromCharCode(c.charCodeAt(0) + 0xbc0) : c);
const isUpper = (c) => c >= "Ა" && c <= "Ჿ";
const fold = (w) => w.replace(/[Ა-Ჿ]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0xbc0));
const first = (w) => upper(w.slice(0, 1)) + w.slice(1);
const parts = (w) => w.split("-").map(first).join("-");

const AFTER_CONSONANT = list("ი მა ს ის ით ად ო ში ზე თან ისთვის ისკენ ისგან იდან ამდე ივით იც მაც საც ისაც შიც ზეც თანაც იდანაც ისა ითა სა ადა");
const AFTER_VOWEL = list("მ ს თი დ ში ზე სთან სთვის სკენ სგან დან მდე ც მაც საც შიც ზეც დანაც სავით სთანაც სა თა და");
const TRUNCATED = list("ის ით ისთვის ისკენ ისგან იდან ისაც იდანაც ისა ითა ები ებმა ებს ების ებით ებად ებო ებში ებზე ებთან ებისთვის ებიდან ებამდე ებიც ებმაც ებსაც");
const ABBREVIATIONS = set("ა.შ ე.წ ე.ი ძვ ახ მაგ იხ სხვ დაახ ბ-ნი ქ-ნი გვ საუკ");
const TITLES = set("პრეზიდენტი პრემიერ-მინისტრი მინისტრი მეფე დედოფალი პატრიარქი კათოლიკოს-პატრიარქი გენერალი პროფესორი იმპერატორი პრინცი პრინცესა ჰერცოგი თავადი ეპისკოპოსი მიტროპოლიტი ექიმი დოქტორი სენატორი კანცლერი ხელმწიფე ცარი სულთანი შაჰი პაპი კარდინალი მერი გუბერნატორი პოლკოვნიკი კაპიტანი ლეიტენანტი მარშალი ადმირალი ბატონი ქალბატონი კნიაზი კნეინა კნიაჟნა ბიძია ძია მღვდელი ბატონიშვილი აზნაური გრაფი ბარონი წმინდა წმიდა ნეტარი არქიეპისკოპოსი დიაკონი აბატი");
const ORGANISATIONS = set("სამინისტრო დეპარტამენტი საბჭო პარტია დირექტორატი სააგენტო კომიტეტი ინსტიტუტი უნივერსიტეტი აკადემია ფედერაცია პარლამენტი საკრებულო ინსპექცია ასოციაცია სასამართლო პროკურატურა");
const MODIFIER_ENDS = list("ის თა ო ური ურ ურმა ული ულ ულმა ელი ელ ელმა");
const WORKS = set("ფილმი სერიალი ტელესერიალი ოპერა ბალეტი რომანი წიგნი ლექსი პოემა მოთხრობა ნოველა პიესა სიმღერა ალბომი სპექტაკლი ჟურნალი გაზეთი ნაწარმოები მიუზიკლი შოუ გადაცემა");
const FUNCTION_WORDS = set("და ან თუ რომ ხოლო მაგრამ ანუ შესახებ მიერ გარეშე შემდეგ მიმართ ნაცვლად გამო შორის წინ");
const CUES = set("ქალაქი სოფელი მდინარე ბატონი ქალბატონი დაბა ტბა მთა ქ");
const PLACE_CUES = new Set([...CUES, ...list("კუნძული ქუჩა გამზირი რაიონი მუნიციპალიტეტი")]);
const KIN = set("და დედა მამა პაპა ქმარი შვილი ცოლი ძმა");
const HEAD_CUES = set("ბატონი დაბა მდინარე ქალბატონი");
const SUFFIXES = set("ში ს ის მა მ ზე თან დან იდან ით თ ად სთვის ისთვის თვის სათვის ისათვის ვით ივით კენ მდე ამდე ზედ შიც საც იც ც ელი ელმა ელს ელის ური ულ");
const STREETS = set("ქუჩა გამზირი მოედანი შესახვევი ხეივანი სანაპირო ჩიხი აღმართი ბულვარი");
const COMPASS = set("დასავლეთ აღმოსავლეთ ჩრდილოეთ სამხრეთ ჩრდილო");
const NUMBERS = set("პირველი მეორე მესამე მეოთხე მეხუთე მეექვსე მეშვიდე მერვე მეცხრე მეათე მეთერთმეტე მეთორმეტე მეცამეტე მეთოთხმეტე მეთხუთმეტე მეთექვსმეტე აღმაშენებელი");
const SAID = set("უთხრა თქვა სთქვა სთქო ჰკითხა კითხა უპასუხა მიუგო მოახსენა მითხრა შეეხვეწა შესძახა დაიძახა დაუძახა იტყოდა ამბობდა ეუბნებოდა შაჰკითხა წამოიძახა დაუმატა განაგრძო იკითხა შეეკითხა უბრძანა დაიყვირა");
const SURNAME_ENDS = list("შვილი ძე იანი ური ული ელი ავა უა ია აია ხია უნია");

/** The word and the citation forms it may be a case form of. */
const lemmas = (w) => {
    const out = new Set([w]);
    const stem = (x) => (w.endsWith(x) && w.length > x.length ? w.slice(0, -x.length) : "");
    const vowel = (s) => VOWELS.includes(s[s.length - 1]);
    for (const x of AFTER_CONSONANT) { const s = stem(x); if (s && !vowel(s)) out.add(s + "ი"); }
    for (const x of AFTER_VOWEL) { const s = stem(x); if (s && vowel(s)) out.add(s); }
    for (const x of TRUNCATED) {
        const s = stem(x);
        if (s) { out.add(s + "ა"); out.add(s + "ე"); if (!vowel(s)) out.add(s + "ი"); }
    }
    return [...out];
};
/** A modifier before its noun: შავ ზღვაში, შავმა ზღვამ. */
const modifiers = (w) => {
    const out = [w];
    if (!VOWELS.includes(w[w.length - 1])) out.push(w + "ი");
    if (w.endsWith("მა") && w.length > 2 && !VOWELS.includes(w[w.length - 3])) out.push(w.slice(0, -2) + "ი");
    return out;
};
const both = (w) => [...lemmas(w), ...modifiers(w)];
const ends = (w, xs) => xs.some((x) => w.endsWith(x));

/** A word list as a minimal automaton (`ABSC`, schema 1, the format of the Georgian spell pack). */
class Words {
    constructor(bytes, alphabet) {
        const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
        if (bytes.length < 28 || String.fromCharCode(...bytes.subarray(0, 4)) !== "ABSC" || view.getUint16(4, true) !== 1)
            throw new Error("Name pack: bad word list.");
        const states = view.getUint32(8, true), edges = view.getUint32(12, true);
        this.root = view.getUint32(16, true);
        const finals = 28 + 4 * (states + 1), symbols = finals + ((states + 7) >> 3), targets = symbols + edges;
        if (bytes.length !== targets + 4 * edges || this.root >= states) throw new Error("Name pack: damaged word list.");
        this.view = view; this.targets = targets;
        this.finals = bytes.subarray(finals, symbols);
        this.symbols = bytes.subarray(symbols, targets);
        this.ids = new Map([...alphabet].map((c, i) => [c, i]));
    }
    /** The state after `word` from the start, or -1. */
    walk(word) {
        let state = this.root;
        for (let i = 0; i < word.length; i++) {
            const id = this.ids.get(word[i]);
            if (id === undefined) return -1;
            let lo = this.view.getUint32(28 + 4 * state, true), hi = this.view.getUint32(32 + 4 * state, true);
            const end = hi;
            while (lo < hi) { const mid = (lo + hi) >> 1; if (this.symbols[mid] < id) lo = mid + 1; else hi = mid; }
            if (lo === end || this.symbols[lo] !== id) return -1;
            state = this.view.getUint32(this.targets + 4 * lo, true);
        }
        return state;
    }
    has(word) {
        const s = this.walk(word);
        return s >= 0 && ((this.finals[s >> 3] >> (s & 7)) & 1) === 1;
    }
}

const KINDS = ["always", "person", "hi", "chi", "clo", "lo", "title"];
const NAME_KINDS = ["always", "person", "hi"];

class Names {
    constructor(bytes) {
        bytes = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
        const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
        if (bytes.length < 12 || String.fromCharCode(...bytes.subarray(0, 4)) !== "ABNP") throw new Error("This is not an Anbani name pack.");
        if (view.getUint32(4, true) !== 1) throw new Error("This name pack needs a newer version of anbani.");
        const start = 12 + view.getUint32(8, true);
        const meta = JSON.parse(new TextDecoder().decode(bytes.subarray(12, start)));
        const lists = {};
        for (const [name, offset, length, alphabet] of meta.lists)
            lists[name] = new Words(bytes.subarray(start + offset, start + offset + length), alphabet);
        for (const name of [...KINDS, "given", "amb", "surname", "common", "span"])
            if (!lists[name]) throw new Error(`Name pack: the list '${name}' is missing.`);
        this.lists = lists;
        this.version = meta.version;
        this.units = new Set(meta.units);
        this.acronyms = new Map(meta.acronyms);
        this.smallWords = new Map(meta.spans);
    }

    /** `text` in Mkhedruli with Mtavruli capitals. `verse` (default true): every line starts with a capital. */
    capitalise(text, { verse = true } = {}) {
        const ws = this.tokens(text, verse);
        for (let i = 0; i < ws.length;) {
            const w = ws[i];
            if (!w.geo || w.suffix || w.f !== w.text || this.units.has(w.f)) { i++; continue; }
            const span = this.spanAt(ws, i);
            if (span) {
                span.forEach((big, k) => {
                    const x = ws[i + k];
                    if (big || this.rule(ws, i + k)) { x.out = parts(x.f); x.cap = true; }
                    else if (x.starts) x.out = first(x.f);
                });
                i += span.length;
                continue;
            }
            const dash = w.f.indexOf("-");
            const head = dash < 0 ? w.f : w.f.slice(0, dash), tail = dash < 0 ? w.f : w.f.slice(dash + 1);
            if (dash >= 0 && this.acronyms.has(head)) { w.out = this.acronyms.get(head) + "-" + tail; w.cap = true; }
            else if (this.acronyms.has(w.f)) { w.out = this.acronyms.get(w.f); w.cap = true; }
            else if (this.rule(ws, i)) { w.out = SUFFIXES.has(tail) ? first(head) + w.f.slice(head.length) : parts(w.f); w.cap = true; }
            else if (dash >= 0 && this.allNames(w.f.split("-"))) {
                w.out = w.f.split("-").map((p) => (SUFFIXES.has(p) ? p : first(p))).join("-");
                w.cap = true;
            } else if (w.starts) w.out = first(w.f);
            i++;
        }
        this.organisations(ws);
        this.titles(ws, text);
        let out = "", end = 0;
        for (const w of ws) { out += text.slice(end, w.a) + w.out; end = w.b; }
        return out + text.slice(end);
    }

    tokens(text, verse) {
        const ws = [];
        let end = 0, start = true;
        for (const m of text.matchAll(TOKEN)) {
            const a = m.index, b = a + m[0].length, gap = text.slice(end, a), p = ws[ws.length - 1];
            const w = { text: m[0], geo: IS_GEO.test(m[0]), f: fold(m[0]), gap, a, b, out: m[0], cap: false, joined: false, stop: false };
            if (p) {
                p.joined = /^[ \u00a0]+$/.test(gap);
                p.stop = gap.startsWith(".");
                const strong = /[!?…]|\.\./.test(gap);
                let ended = strong
                    || (gap.includes(".") && !(p.geo && (p.f.length === 1 || ABBREVIATIONS.has(p.f) || this.units.has(p.f))))
                    || gap.includes("\n\n") || (verse && gap.includes("\n"));
                if (ended && strong && !gap.includes("\n")
                    && (/[—–]/.test(gap) || !/\s/.test(gap) || (/["“”»]/.test(gap) && SAID.has(w.f)))) ended = false;
                if (/\n\s*[—–-]\s*["„“”«]?\n?$/.test(gap)) ended = true;
                if (ended ? !p.cut : /:\s*[—–-]?\s*["„“«]\n?$/.test(gap)
                    || (/(^|[\s([—–-])["„“«]\n?$/.test(gap) && isSpeech(text.slice(a, a + 400)))) start = true;
            }
            w.suffix = w.geo && gap === "-" && p !== undefined && !p.geo;
            w.starts = start && !w.suffix;
            w.cut = /^-\s/.test(text.slice(b, b + 2));
            if (!w.suffix) start = false;
            ws.push(w);
            end = b;
        }
        return ws;
    }

    kind(w) {
        const among = (x, ks) => ks.find((k) => this.lists[k].has(x));
        const found = among(w, KINDS);
        if (found) return found;
        const common = this.lists.common;
        if (w.endsWith("სა") && !common.has(w)) { const k = among(w.slice(0, -1), KINDS); if (k) return k; }
        if (w.length > 5 && ends(w, ["შია", "ზეა", "თანაა"]) && !common.has(w)) return among(w.slice(0, -1), NAME_KINDS);
        return undefined;
    }
    isName(w) { return NAME_KINDS.includes(this.kind(w)); }
    /** შრი-ლანკა, იერემია-ს: every part is a name, or a case ending after the first. */
    allNames([head, ...rest]) {
        const name = (p) => p.length > 2 && !this.lists.common.has(p) && (this.isName(p) || this.isName(p + "ი"));
        return name(head) && rest.every((p) => SUFFIXES.has(p) || name(p));
    }
    isSurname(w) { return lemmas(w).some((l) => this.lists.surname.has(l)); }

    /** Whether the word at `i` takes a capital for what it is, not for where it stands. */
    rule(ws, i) {
        const { given, amb, common, surname, title } = this.lists;
        const w = ws[i], f = w.f, after = ws[i + 1], before = ws[i - 1];
        const nx = after && w.joined && after.geo && !after.suffix ? after : null;
        const pv = before && before.joined && before.geo ? before : null;
        if (w.cut) return false;
        if (FUNCTION_WORDS.has(f) || f.length === 1)
            return f.length === 1 && w.stop && !(before && !before.geo && /^\d+$/.test(before.text)) && !!after && (this.kind(after.f) === "person" || this.isSurname(after.f));
        const kind = this.kind(f), last = pv ? pv.f[pv.f.length - 1] : "", z = f[f.length - 1];
        if (NAME_KINDS.includes(kind)) return true;
        const isCommon = common.has(f);
        if (pv && (given.has(pv.f) || (amb.has(pv.f) && pv.cap))) {
            const L = lemmas(f);
            if (!isCommon && ((given.has(pv.f) && L.some((l) => surname.has(l) && !common.has(l))) || (f.length > 4 && L.some((l) => ends(l, SURNAME_ENDS))))) return true;
            if (L.some((l) => NUMBERS.has(l)) && !ends(f, ["ად", "ში"])
                && ((!VOWELS.includes(last) && f !== "პირველი") || (!NUMBERS.has(f) && !L.includes("პირველი")))) return true;
        }
        if (given.has(f) && (!isCommon || (nx && this.isSurname(nx.f)))) return true;
        if (kind === "lo" || kind === "chi" || kind === "clo" || amb.has(f)) {
            if (pv && ((!VOWELS.includes(last) && CUES.has(pv.f + "ი")) || (HEAD_CUES.has(pv.f) && VOWELS.includes(z)))) return true;
            if (nx && amb.has(f) && !common.has(nx.f) && lemmas(nx.f).some((l) => (ends(l, SURNAME_ENDS) && surname.has(l))
                || (ends(l, ["შვილი", "ძე"]) && l.length > 5))) return true;
        }
        if (nx && !KIN.has(f) && (TITLES.has(f) || (title.has(f) && VOWELS.includes(z))
            || (!(VOWELS + "სთდმ").includes(z) && (TITLES.has(f + "ი") || title.has(f + "ი"))))
            && (this.kind(nx.f) === "person" || given.has(nx.f)) && !(z === "ი" && ends(nx.f, ["ს", "მა", "სა", "მ"]))) return true;
        if (pv && pv.cap && last === "ს" && lemmas(f).some((l) => STREETS.has(l))) return true;
        if (nx && COMPASS.has(f) && ["always", "hi"].includes(this.kind(nx.f))) return true;
        return !!pv && !isCommon && f.length >= 4 && kind === undefined && !VOWELS.includes(last) && PLACE_CUES.has(pv.f + "ი");
    }

    /** The longest multi-word name that starts at `i`: for each word whether it is big. */
    spanAt(ws, i) {
        const spans = this.lists.span;
        const open = (p) => spans.walk(p + " ") >= 0;
        if (!ws[i].geo || ws[i].suffix) return null;
        let fronts = modifiers(ws[i].f).filter(open), best = null;
        for (let k = 1; k < 6 && fronts.length; k++) {
            const w = ws[i + k];
            if (!w || !ws[i + k - 1].joined || !w.geo || w.suffix) break;
            const L = lemmas(w.f), M = modifiers(w.f);
            for (const p of fronts) for (const l of L) if (spans.has(p + " " + l)) best = p + " " + l;
            fronts = fronts.flatMap((p) => M.map((m) => p + " " + m)).filter(open);
        }
        if (!best) return null;
        const small = this.smallWords.get(best);
        return best.split(" ").map((x, k) => (small === undefined ? !FUNCTION_WORDS.has(x) : small[k] === "1"));
    }

    /** An institution with a name in front of it: every word up to the head is big. */
    organisations(ws) {
        const fits = (f) => f.length > 2 && !FUNCTION_WORDS.has(f) && ends(f, MODIFIER_ENDS);
        ws.forEach((w, h) => {
            if (!w.geo || w.suffix || !lemmas(w.f).some((l) => ORGANISATIONS.has(l) && !w.f.startsWith(l.slice(0, -1) + "ებ"))) return;
            let a = h;
            while (a && h - a < 7 && ws[a - 1].joined && ws[a - 1].geo
                && (fits(ws[a - 1].f) || (ws[a - 1].f === "და" && a > 1 && ws[a - 2].joined && fits(ws[a - 2].f)))) a--;
            let n = -1;
            for (let k = a; k < h && n < 0; k++) if (ws[k].cap) n = k;
            if (n < 0 && a && ws[a - 1].cap && ws[a - 1].joined && ws[a - 1].f.endsWith("ს")) n = a - 1;
            if (n < 0) return;
            for (let k = n + 1; k <= h; k++) if (ws[k].f !== "და" && !ws[k].cap) { ws[k].out = parts(ws[k].f); ws[k].cap = true; }
        });
    }

    /** A quoted title right after a work noun: რომანი „დიდოსტატის მარჯვენა“. */
    titles(ws, text) {
        ws.forEach((w, i) => {
            if (!i || !/^\s*(?:[-–—]\s*)?["„“«]\s*$/.test(w.gap) || !ws[i - 1].geo || !both(ws[i - 1].f).some((l) => WORKS.has(l))) return;
            for (let k = i; k < Math.min(ws.length, i + 8); k++) {
                const gap = k + 1 < ws.length ? ws[k + 1].gap : text.slice(ws[k].b);
                if (/^\s*["“”»]/.test(gap)) {
                    for (const x of ws.slice(i, k + 1))
                        if (x.geo && (x === w || !FUNCTION_WORDS.has(x.f))) { x.out = parts(x.f); x.cap = true; }
                    return;
                }
                if (/[\n.!?:;…]/.test(gap)) return;
            }
        });
    }
}

const isSpeech = (rest) => {
    const close = rest.search(/["“”»]/);
    if (close < 0) return false;
    const inside = rest.slice(0, close);
    return /[,.!?…]/.test(inside) || inside.split(/\s+/).filter(Boolean).length >= 4;
};

/** Open a name pack (Uint8Array or ArrayBuffer). Pass the result as `convert(text, from, to, { names })`. */
const open = (bytes) => new Names(bytes);

export { open, Names, fold, FUNCTION_WORDS };
export default { open };
