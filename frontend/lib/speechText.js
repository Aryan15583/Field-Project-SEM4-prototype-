/*
 * Turns lesson text into short pieces a voice can read naturally (used by lib/speech.js).
 * - Code is not read symbol by symbol: a run of code lines becomes "Here's a code example on your screen", followed by
 *   its plain-English comments (// ..., # ..., -- ..., <!-- -->), which explain what each line does.
 * - Words in CAPITALS (the lessons use them for emphasis) are read as words, not spelled out; real acronyms stay.
 * - Long text is cut into sentences: browsers read short pieces more reliably (Chrome stops very long ones).
 */
const ACRONYMS = new Set(["HTML", "HTTP", "HTTPS", "JSON", "ASCII", "UTF", "CRUD", "REST", "NULL", "SQL", "CSS", "API", "URL", "CPU", "RAM", "DSA", "OOP"]);

const CODE_LINE = [
  /[;{}]\s*(\/\/.*)?$/, // ends like C / Java / JavaScript / CSS / SQL
  /^\s{2,}\S/, // indented
  /^\s*#(?!\s*[A-Z][a-z])/, // a Python comment or #include (but not "# Heading")
  /^\s*(#include|import |from \S+ import|def |class \w|public |private |static |int |long |double |float |char |bool |boolean |String |void |var |let |const |function |print\(|printf\(|cout|cin|System\.|console\.|git |\$ |<\/?[a-z][\w-]*[\s>/])/,
  /^\s*(for|while|if)\s*\(/, // C-style control flow
  /^\s*for [\w, ]+ in .*[([].*:\s*(#.*)?$/, // for i, name in enumerate(...):  (needs a bracket: prose has none)
  /^\s*(for \w+(, ?\w+)* in [^,]+|while [^,]+|if [^,]+|elif [^,]+|else|try|except[^,]*|def [^,]+|with [^,]+):\s*(#.*)?$/, // Python blocks (lower case, no commas: prose like "for example, ...:" is not code)
  /^\s*[\w.[\]"']+\s*(=|\+=|-=|\*=|==|=>)\s*\S/, // x = 5
  /^\s*[\w.]+\(.*\)\s*$/, // a lone call: print("hi")
  /^\s*[^\s#][^#]*[()[\]."'=+*/%<>][^#]*\s#\s/, // an expression followed by a Python comment: word[0]  # 'P'
  /^\s*\S[^/]*[()[\]."'=+*%<>][^/]*\s\/\/\s/, // an expression followed by a // comment
  /^\s*(SELECT|FROM|WHERE|GROUP BY|ORDER BY|HAVING|INSERT INTO|VALUES|UPDATE|SET|DELETE FROM|CREATE TABLE|ALTER TABLE|DROP TABLE|JOIN|LEFT JOIN|INNER JOIN|LIMIT|WITH|UNION)\b(?!.*[.?!]\s*$)/, // SQL (prose ends with a full stop)
];

export const isCodeLine = (line) => line.trim() !== "" && CODE_LINE.some((re) => re.test(line));

function commentOf(line) {
  const m =
    line.match(/\/\/\s*(.+)$/) || line.match(/<!--\s*(.+?)\s*-->/) || line.match(/(?:^|\s)#\s+(.+)$/) || line.match(/\s--\s+(.+)$/);
  return m ? m[1].trim() : "";
}

const HTML_TAGS = "html|head|body|title|p|h[1-6]|ul|ol|li|a|img|div|span|strong|em|b|i|u|br|hr|table|thead|tbody|tr|td|th|form|input|button|label|style|script|link|meta|section|header|footer|nav|main|article|aside|select|option|textarea|video|audio|iframe|code|pre";
const CLOSE_TAG = new RegExp(`</(${HTML_TAGS})>`, "gi");
const OPEN_TAG = new RegExp(`<(${HTML_TAGS})(\\s[^>]*)?/?>`, "gi");

export function speakable(text) {
  return String(text)
    .replace(/#include\s*<([\w.]+)>/g, "include $1") // #include <iostream>
    .replace(CLOSE_TAG, " closing $1 tag ") // </p>
    .replace(OPEN_TAG, " $1 tag ") // <h1>
    .replace(/std::(cout|cin|cerr|endl)/g, (_, w) => ({ cout: "c out", cin: "c in", cerr: "c err", endl: "end line" })[w])
    .replace(/std::/g, "")
    .replace(/\s*(<<|>>)\s*/g, ", ")
    .replace(/!=/g, " not equal to ")
    .replace(/==/g, " equals ")
    .replace(/>=/g, " greater than or equal to ")
    .replace(/<=/g, " less than or equal to ")
    .replace(/\b[A-Z][A-Z0-9]{3,}\b/g, (w) => (ACRONYMS.has(w) ? w : w.toLowerCase())) // PROGRAM -> program, keep JSON
    .replace(/\be\.g\./gi, "for example")
    .replace(/\bi\.e\./gi, "that is")
    .replace(/\s*->\s*/g, " to ")
    .replace(/\s&\s/g, " and ")
    .replace(/\s+/g, " ")
    .trim();
}

function sentences(paragraph, max = 220) {
  const out = [];
  for (const s of paragraph.split(/(?<=[.!?:])\s+(?=[A-Z0-9"'(])/)) {
    if (s.length <= max) out.push(s);
    else {
      let cur = "";
      for (const part of s.split(/(?<=,)\s+/)) {
        if ((cur + " " + part).trim().length > max && cur) {
          out.push(cur.trim());
          cur = part;
        } else cur = `${cur} ${part}`;
      }
      if (cur.trim()) out.push(cur.trim());
    }
  }
  return out;
}

/** Lesson text -> the list of pieces to read, in order. */
export function toSpeech(text) {
  const pieces = [];
  let prose = [];
  let code = null;
  const flushProse = () => {
    const para = speakable(prose.join(" "));
    if (para) pieces.push(...sentences(para));
    prose = [];
  };
  const flushCode = () => {
    if (!code) return;
    pieces.push("Here's a code example on your screen.");
    for (const c of code.slice(0, 8)) pieces.push(speakable(c));
    code = null;
  };
  for (const line of String(text || "").replace(/\r\n/g, "\n").split("\n")) {
    if (isCodeLine(line)) {
      flushProse();
      code = code || [];
      const c = commentOf(line);
      if (c) code.push(c);
    } else if (line.trim() === "") {
      flushProse();
      // a blank line inside a code example does not end it
    } else {
      flushCode();
      // list items and short lines are their own sentence
      if (/^\s*(\d+[.)]|[-*•])\s+/.test(line)) {
        flushProse();
        const item = speakable(line.replace(/^\s*[-*•]\s+/, "")); // "1. Say Hello." stays one piece
        if (item) pieces.push(item);
      } else prose.push(line.trim());
    }
  }
  flushProse();
  flushCode();
  return pieces.filter((p) => /[A-Za-z0-9]/.test(p));
}

/** A question (and its options) -> pieces to read. */
export function questionToSpeech(prompt, options) {
  const pieces = toSpeech(prompt);
  if (Array.isArray(options) && options.length) {
    pieces.push("Your options are:");
    options.forEach((o, i) => pieces.push(`${i + 1}. ${speakable(o)}`));
  }
  return pieces;
}
