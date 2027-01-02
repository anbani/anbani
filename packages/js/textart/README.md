# TextArt

Text Art generator by Anbani.ge

## Demo

Play around with the derivative project here ჻ <https://anbani.ge/textart>

Available as an `npx` executable as well!
```bash
npx anbani-textart "ჰელოუ" "Anbani Block Small"
     your text -------^               ^--- optional font key
```
![npx demo](https://gach.ml/assets/projects/textart-vid.gif)


## EZ Quickstart
Play with this fiddle <https://jsfiddle.net/georgegach/g96dks5p/58/> or create `index.html` file, open in text editor and paste in this code below.
```html
<!DOCTYPE html>
<head>
    <script src="https://cdn.jsdelivr.net/npm/anbani-textart@1.8.0/dist/TextArt.js"></script>
</head>
<body>
    <pre id="art"></pre>

    <script>
        window.onload = () => {
            document.querySelector('#art').textContent = window['anbani-textart'].generate(
                'Anbani Block Regular',
                'გამარჯობა'
            )
        }
    </script>
</body>
</html>
```
Because `<pre/>` tags use `font-family: monospace` fonts by default, the textart will be rendered almost correctly. You could further tweak by adding `line-height: 1.2em` or even better by using `Fira Code` font.

## Proper Installation

```bash
npm i anbani-textart --save
```

## Building from source

Source in this checkout lives at `packages/js/textart`.
From the monorepo checkout:

```bash
cd packages/js/textart
npm install
npm run build
npm test
```

The complete package directory also builds with these commands when copied
outside the monorepo. Webpack and the print step use committed package-local
font definitions; package builds do not parse YAML, run root generators, or
require a sibling package or Rust.

For checkout source builds, use `dist/TextArt.js` or import the ESM default from
`src/TextArt.mjs` in the package directory.

## Usage

```javascript
import textArt from 'anbani-textart';

textArt.keys
// [
//   'Anbani Braille',      'Anbani Braille Small',
//   'Anbani Block Regular', 'Anbani Block Small',
//   'Anbani Block Shadow',  'Anbani Block Shaded', 'Anbani Block Dotted',
//   'Anbani Cross-Stitch',
//   'Anbani Scene',        'Anbani Stipple',      'Anbani Wireframe',
//   'Anbani Burin',        'Anbani Cloison',      'Anbani Footlights',
//   'Anbani Backslash',    'Anbani Sundial',      'Anbani Chrdili',
//   'Anbani Chukurtma',    'Anbani Frond',        'Anbani Conveyor',
//   'Anbani Skybridge',    'Anbani Kilim',        'Anbani Niello',
//   'Anbani Murmuration',  'Anbani Orca',         'Anbani Palace',
//   'Anbani Slipstream',   'Anbani Via',           'Anbani Aivani',
//   'Anbani StarChart',
//   'Anbani Lines Double',  'Anbani Lines Thin',   'Anbani Lines Light',
//   'Anbani Afterglow',    'Anbani Louver',
//   'Anbani Sample Style'
// ]

textArt.generate('Anbani Block Regular', 'გამარჯობა')

  ████   ████▄ ██████  ████▄ ███████   ██   ███████  █▄▄    ████▄
    ██      ██     ██     ██ ██      ▀▀██▀▀ ██ █ ██   ██       ██
 ██████     ██ ██████     ██ ███████   ▀▀██ ██ ▀ ██ ██████     ██
 ██  ██ ▄▄  ██ ██  ██ ▄▄  ██ ██ █ ██ ▄▄  ██ ██   ██ ██  ██ ▄▄  ██
 ██████ ██████ ██████ ██████ ██   ██ ██████ ██   ██ ██████ ██████

textArt.generate('Anbani Block Small', 'მაინც გავფრინდებით')

▀▀█  ▀█ █▀█ █▀▀ █▝█   ▝█   ▀█ █▀█ ▛▛█ █▀▀▀ █▀█ █▀▀ █▀█ █▀█ ▝▆  █▀█ █▜▛█
█▀█   █ █ █ █▀█ █▝█   █▀█   █  ▝█ ▙▌█ █▜▛█ █ █ █▀█ █▄█   █ █▀█ █ █ █▐▌█
█▄█ █▄█ █ █ █▄█ █▄█   █▄█ █▄█ █▄█ ▆▄█ █▝▘█ █ █ █▄█ █▄▄ █▄█ █▄█ █ █ █▟▌█

textArt.generate('Anbani Block Shadow', 'ანბანი')

 ████▄  ██████   █▄▄     ████▄  ██████  ██████  
  ░░██░ ██░░░░░   ██░     ░░██░ ██░░░░░ ██░░██░
    ██░ ██████  ██████      ██░ ██████  ██░ ██░
▄▄  ██░ ██░░██░ ██░░██░ ▄▄  ██░ ██░░██░ ██░ ██░
██████░ ██████░ ██████░ ██████░ ██████░ ██░ ██░
 ░░░░░░  ░░░░░░  ░░░░░░  ░░░░░░  ░░░░░░  ░░  ░░

textArt.generate('Anbani Block Shaded', 'ანბანი')

 ░░░░░ ░░░░░░  ░░░    ░░░░░ ░░░░░░ ░░░░░░
    ▒▒ ▒▒       ▒▒       ▒▒ ▒▒     ▒▒  ▒▒
    ▓▓ ▓▓▓▓▓▓ ▓▓▓▓▓▓     ▓▓ ▓▓▓▓▓▓ ▓▓  ▓▓
▓▓  ▓▓ ▓▓  ▓▓ ▓▓  ▓▓ ▓▓  ▓▓ ▓▓  ▓▓ ▓▓  ▓▓
██████ ██████ ██████ ██████ ██████ ██  ██

textArt.generate('Anbani Block Dotted', 'ანბანი')

 ●●●●· ●●●●●●  ●··    ●●●●· ●●●●●● ●●●●●●
    ●● ●●       ●●       ●● ●●     ●●  ●●
    ●● ●●●●●● ●●●●●●     ●● ●●●●●● ●●  ●●
··  ●● ●●  ●● ●●  ●● ··  ●● ●●  ●● ●●  ●●
●●●●●● ●●●●●● ●●●●●● ●●●●●● ●●●●●● ●●  ●●

textArt.generate('Anbani Cross-Stitch', 'ანბანი')

 ××××· ××××××  ×··    ××××· ×××××× ××××××
    ×× ××       ××       ×× ××     ××  ××
    ×× ×××××× ××××××     ×× ×××××× ××  ××
··  ×× ××  ×× ××  ×× ··  ×× ××  ×× ××  ××
×××××× ×××××× ×××××× ×××××× ×××××× ××  ××

textArt.fonts['Anbani Block Regular'].author
// Giorgi Gachechiladze

textArt.fonts['Anbani Block Regular'].contact
// https://github.com/georgegach
```

### Fonts designed with AI models

Nine fonts added in 1.9.0, five in 1.10.0, seven in 1.11.0 and three in 1.12.0 were drawn by AI models and art-directed, curated and picked by Giorgi Gachechiladze. Each font's `author.name` credits both:

| Font | Model | Style |
|---|---|---|
| Anbani Scene | Claude Fable 5.2 (Anthropic) | ANSI-scene greyscale, lit from one side |
| Anbani Stipple | Claude Fable 5.2 (Anthropic) | inflated braille stipple |
| Anbani Wireframe | Claude Fable 5.2 (Anthropic) | transparent extruded wireframe |
| Anbani Burin | GPT-6.2 Astra (OpenAI) | engraved banknote hatching |
| Anbani Cloison | GPT-6.2 Astra (OpenAI) | cloisonné enamel (minankari) cells |
| Anbani Footlights | GPT-6.2 Astra (OpenAI) | one-point perspective |
| Anbani Backslash | Gemini 4 Neon (Google) | ASCII oblique extrusion |
| Anbani Sundial | Gemini 4 Neon (Google) | long cast shadow |
| Anbani Chrdili | Grok 4.7 (xAI) | ASCII cast shadow fading in density (chrdili: shadow) |
| Anbani Chukurtma | Claude Opus 5.6 (Anthropic) | two-strand knotwork like a carved church frieze (chukurtma: carved ornament) |
| Anbani Frond | Claude Opus 5.6 (Anthropic) | fern fronds: a midrib with leaflets |
| Anbani Conveyor | Claude Opus 5.6 (Anthropic) | conveyor belts with chevrons that run the way the pen does |
| Anbani Skybridge | Claude Opus 5.6 (Anthropic) | panel towers joined by bridges, with rooftops |
| Anbani Afterglow | Claude Opus 5.6 (Anthropic) | oscilloscope sweeps that decay like phosphor |
| Anbani Louver | Gemini Helium (Google) | letterforms cut through horizontal shutter slats |
| Anbani Kilim | GPT-6.3 Astra (OpenAI) | woven diamond motifs and serrated edges |
| Anbani Niello | GPT-6.3 Astra (OpenAI) | silver chain links made of figure eights and infinity signs |
| Anbani Murmuration | GPT-6.3 Astra (OpenAI) | flocks of ASCII letters and punctuation |
| Anbani Orca | GPT-6.3 Astra (OpenAI) | broad curves with almond-shaped cutouts |
| Anbani Palace | GPT-6.3 Astra (OpenAI) | fluted columns and stepped arches |
| Anbani Slipstream | GPT-6.3 Astra (OpenAI) | slanted strokes with tapered speed lines |
| Anbani Via | GPT-6.3 Astra (OpenAI) | circuit traces with round contacts and square pads |
| Anbani Aivani | Gemini Helium (Google) | carved wooden balcony rails and pierced diamonds |
| Anbani StarChart | Gemini Helium (Google) | stars joined by fine constellation lines |

Burin, Cloison and Footlights take their letterforms from Anbani Pixel (OFL-1.1) by Giorgi Gachechiladze.

Alternatively you can import `anbani-textart` in `CommonJS` enviroment as well:

```javascript
const textArt = require('anbani-textart')
```
