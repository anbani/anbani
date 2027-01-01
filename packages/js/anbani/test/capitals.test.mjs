import assert from "node:assert";
import { readFileSync } from "node:fs";
import anbani, { capitals, core } from "../src/anbani.mjs";

const at = (name) => new URL(`./fixtures/${name}`, import.meta.url);
const rows = JSON.parse(readFileSync(at("capitals.json"), "utf8"));
const bytes = readFileSync(at("names-test.anbn")); // only the names these sentences need

describe("capitals", function () {
    const names = capitals.open(bytes);

    it("writes every test sentence as expected", function () {
        for (const [input, expected] of rows) assert.strictEqual(names.capitalise(input), expected);
    });

    it("never changes anything but the case", function () {
        const small = (s) => core.convert(s, "mtavruli", "mkhedruli");
        for (const [input] of rows) assert.strictEqual(small(names.capitalise(input)), small(input));
    });

    it("puts name capitals into all four two-case scripts", function () {
        const to = (script) => core.convert("ლაშა ყანდაშვილი აშშ-ში ცხოვრობს.", "mkhedruli", script, { names });
        assert.strictEqual(to("tfileliseuli"), "Ლაშა Ყანდაშვილი ᲐᲨᲨ-ში ცხოვრობს.");
        assert.strictEqual(to("shanidziseuli"), "Ⴊაშა Ⴗანდაშვილი ႠႸႸ-ში ცხოვრობს.");
        assert.strictEqual(to("khutsuri"), "Ⴊⴀⴘⴀ Ⴗⴀⴌⴃⴀⴘⴅⴈⴊⴈ ႠႸႸ-ⴘⴈ ⴚⴞⴍⴅⴐⴍⴁⴑ.");
        assert.strictEqual(to("დეკორატიული"), "ႪᲐᲨᲐ ႷᲐᲜᲓᲐᲨᲕᲘᲚᲘ ႠႸႸ-ᲨᲘ ᲪᲮᲝᲕᲠᲝᲑᲡ.");
    });

    it("starts verse lines with a capital unless told not to, and keeps hand-marked letters", function () {
        const go = (options) => core.convert("ერთი ა'ნბანი\nორი", "mkhedruli", "tfileliseuli", { names, ...options });
        assert.strictEqual(go(), "Ერთი Ანბანი\nᲝრი");
        assert.strictEqual(go({ verse: false }), "Ერთი Ანბანი\nორი");
    });

    it("keeps apostrophes as text when marks are off", function () {
        const go = (options) => core.convert("რ'ომელი", "mkhedruli", "tfileliseuli", options);
        assert.strictEqual(go(), "Რომელი");
        assert.strictEqual(go({ marks: false }), "Რ'ომელი");
        assert.strictEqual(go({ marks: false, names }), "Რ'ომელი");
    });

    it("leaves convert alone without a pack and refuses a damaged one", function () {
        assert.strictEqual(core.convert("ლაშა ყანდაშვილი", "mkhedruli", "tfileliseuli"), "Ლაშა ყანდაშვილი");
        assert.throws(() => anbani.capitals.open(new Uint8Array(20)), /not an Anbani name pack/);
        assert.throws(() => capitals.open(bytes.subarray(0, bytes.length - 5)), /damaged|missing/);
    });
});
