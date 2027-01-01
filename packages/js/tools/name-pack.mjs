// node name-pack.mjs SOURCES OUT VERSION: pack the name lists for anbani's capitals (src/lib/capitals.mjs).
// SOURCES: forms.<kind>.txt, given.txt, given.amb.txt, surname.txt, common.txt, unit.txt, acronym.tsv, span.tsv.
// The same sources give the same bytes. Word lists are minimal automata, built as in Daciuk et al. (2000).
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { FUNCTION_WORDS, fold } from "../anbani/src/lib/capitals.mjs";

const [dir, out, version] = process.argv.slice(2);
if (!version) throw new Error("usage: name-pack.mjs SOURCES OUT VERSION");
const lines = (name) => readFileSync(join(dir, name), "utf8").split("\n").filter(Boolean);

const automaton = (input) => {
    const words = [...new Set(input)].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
    const alphabet = [...new Set(words.join(""))].sort();
    if (alphabet.length > 256) throw new Error("more than 256 letters");
    const ids = new Map(alphabet.map((c, i) => [c, i]));
    const register = new Map(), states = [];
    const node = () => ({ final: false, edges: [], id: -1 });
    const root = node();
    const settle = (path, depth) => {
        for (let d = path.length - 1; d > depth; d--) {
            const child = path[d], parent = path[d - 1];
            const key = (child.final ? "1" : "0") + child.edges.map(([s, t]) => s + ":" + t.id).join(",");
            const same = register.get(key);
            if (same) parent.edges[parent.edges.length - 1][1] = same;
            else { child.id = states.push(child) - 1; register.set(key, child); }
        }
        path.length = depth + 1;
    };
    const path = [root];
    let previous = "";
    for (const w of words) {
        let common = 0;
        while (common < w.length && common < previous.length && w[common] === previous[common]) common++;
        settle(path, common);
        for (let i = common; i < w.length; i++) {
            const next = node();
            path[path.length - 1].edges.push([ids.get(w[i]), next]);
            path.push(next);
        }
        path[path.length - 1].final = true;
        previous = w;
    }
    settle(path, 0);
    root.id = states.push(root) - 1;
    const edges = states.reduce((n, s) => n + s.edges.length, 0);
    const finals = 28 + 4 * (states.length + 1), symbols = finals + Math.ceil(states.length / 8), targets = symbols + edges;
    const bytes = Buffer.alloc(targets + 4 * edges);
    bytes.write("ABSC", 0, "latin1"); bytes.writeUInt16LE(1, 4);
    [states.length, edges, root.id, alphabet.length, 0].forEach((v, i) => bytes.writeUInt32LE(v, 8 + 4 * i));
    let e = 0;
    states.forEach((s, i) => {
        bytes.writeUInt32LE(e, 28 + 4 * i);
        if (s.final) bytes[finals + (i >> 3)] |= 1 << (i & 7);
        for (const [symbol, target] of s.edges) { bytes[symbols + e] = symbol; bytes.writeUInt32LE(target.id, targets + 4 * e++); }
    });
    bytes.writeUInt32LE(e, 28 + 4 * states.length);
    return { bytes, alphabet: alphabet.join(""), words: words.length };
};

const big = (word) => (word[0] >= "Ა" && word[0] <= "Ჿ" ? "1" : "0");
const spans = new Map();
for (const line of lines("span.tsv")) {
    const [term, cased, p] = line.split("\t");
    if (Number(p) >= 0.5 && term.includes(" ")) spans.set(term, cased.split(" ").map(big).join(""));
}
const usual = (term) => term.split(" ").map((w) => (FUNCTION_WORDS.has(w) ? "0" : "1")).join("");
const sources = {
    ...Object.fromEntries(["always", "person", "hi", "chi", "clo", "lo", "title"].map((k) => [k, lines(`forms.${k}.txt`)])),
    given: lines("given.txt"), amb: lines("given.amb.txt"), surname: lines("surname.txt"), common: lines("common.txt"),
    span: [...spans.keys()],
};
const lists = [], blobs = [];
let offset = 0;
for (const [name, words] of Object.entries(sources)) {
    const { bytes, alphabet, words: n } = automaton(words);
    lists.push([name, offset, bytes.length, alphabet]);
    blobs.push(bytes);
    offset += bytes.length;
    console.log(name, n, "words", bytes.length, "bytes");
}
const acronyms = new Map(lines("acronym.tsv").map((l) => l.split("\t")).filter((a) => Number(a[2]) >= 0.5).map((a) => [a[0], a[1]]));
for (const [form, cased] of acronyms) if (fold(cased) !== form) throw new Error(`acronym ${form} is not ${cased}`);
const meta = Buffer.from(JSON.stringify({
    version, units: lines("unit.txt"), acronyms: [...acronyms],
    spans: [...spans].filter(([term, mask]) => mask !== usual(term)), lists,
}));
const head = Buffer.alloc(12);
head.write("ABNP", 0, "latin1"); head.writeUInt32LE(1, 4); head.writeUInt32LE(meta.length, 8);
writeFileSync(out, Buffer.concat([head, meta, ...blobs]));
