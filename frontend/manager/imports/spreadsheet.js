// Only plain tabular values are supported. Never evaluate formulas or follow external links.
const decoder = new TextDecoder("utf-8", { fatal: true });
const maxRows = 500;

export function csvRows(text) {
  const rows = [];
  const separator = text.split(/[\r\n]/, 1)[0].includes(";") ? ";" : ",";
  let cells = [], value = "", quoted = false, closed = false, line = 1, number = 1;
  for (let i = 0; i <= text.length; i++) {
    const c = text[i] ?? "\n";
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { value += '"'; i++; }
      else if (c === '"') { quoted = false; closed = true; }
      else { value += c; if (c === "\n") line++; }
    } else if (c === separator || c === "\n" || c === "\r") {
      cells.push(value.trim());
      if (cells.length > 32) throw Error("Too many columns.");
      value = "";
      closed = false;
      if (c === separator) continue;
      if (cells.some(Boolean)) rows.push({ number, cells });
      if (rows.length > maxRows + 1) throw Error("Maximum 500 data rows.");
      if (c === "\r" && text[i + 1] === "\n") i++;
      number = ++line;
      cells = [];
    } else if (c === '"' && !value && !closed) quoted = true;
    else if (closed || c === '"') throw Error("Invalid CSV quoting on line " + line);
    else value += c;
  }
  if (quoted) throw Error("Unclosed quote on line " + number);
  return rows;
}

// Read only the requested OOXML parts via the ZIP central directory. Bound actual
// decompressed bytes as well as declared sizes before handing XML to DOMParser.
function workbook(buffer) {
  const view = new DataView(buffer);
  const u16 = i => view.getUint16(i, true);
  const u32 = i => view.getUint32(i, true);
  let end = buffer.byteLength - 22;
  while (end >= 0 && u32(end) !== 0x06054b50) end--;
  if (end < 0) throw Error("Invalid XLSX archive.");
  const entries = new Map();
  let pos = u32(end + 16);
  for (let n = u16(end + 10); n > 0; n--) {
    if (u32(pos) !== 0x02014b50) throw Error("Invalid ZIP directory.");
    const length = u16(pos + 28);
    const name = decoder.decode(new Uint8Array(buffer, pos + 46, length));
    entries.set(name, pos);
    pos += 46 + length + u16(pos + 30) + u16(pos + 32);
  }
  let remaining = 8 * 1024 * 1024;
  return async name => {
    const p = entries.get(name);
    if (p == null || ![0, 8].includes(u16(p + 10)) || (u16(p + 8) & 1)) throw Error("Unsupported workbook.");
    const local = u32(p + 42);
    const offset = local + 30 + u16(local + 26) + u16(local + 28);
    const size = u32(p + 24);
    if (size > remaining) throw Error("Workbook is too large. Export as CSV.");
    let stream = new Blob([new Uint8Array(buffer, offset, u32(p + 20))]).stream();
    if (u16(p + 10) === 8) stream = stream.pipeThrough(new DecompressionStream("deflate-raw"));
    const output = new Uint8Array(size);
    let written = 0;
    for await (const chunk of stream) {
      output.set(chunk, written);
      written += chunk.length;
    }
    remaining -= size;
    const xml = decoder.decode(output);
    if (written !== size || /<!DOCTYPE/i.test(xml)) throw Error("Invalid workbook XML.");
    const doc = new DOMParser().parseFromString(xml, "application/xml");
    if (doc.querySelector("parsererror")) throw Error("Unreadable workbook XML.");
    return doc;
  };
}

async function excelRows(buffer) {
  const read = workbook(buffer);
  const book = await read("xl/workbook.xml");
  const links = [...(await read("xl/_rels/workbook.xml.rels")).querySelectorAll("Relationship")];
  const sheetId = book.querySelector("sheet")?.getAttributeNS(
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships", "id");
  const part = link => {
    const target = link.getAttribute("Target");
    return read(target.startsWith("/") ? target.slice(1) : "xl/" + target);
  };
  const sheet = links.find(link => link.getAttribute("Id") === sheetId && link.getAttribute("Type").endsWith("/worksheet"));
  if (!sheet) throw Error("The first sheet must be a worksheet.");
  const strings = links.find(link => link.getAttribute("Type").endsWith("/sharedStrings"));
  const content = node => [...node.querySelectorAll("t")].map(t => t.textContent).join("").trim();
  const shared = strings ? [...(await part(strings)).querySelectorAll("si")].map(content) : [];
  const rows = [];
  for (const row of (await part(sheet)).querySelectorAll("sheetData > row")) {
    const number = Number(row.getAttribute("r"));
    const cells = [];
    for (const cell of row.querySelectorAll("c")) {
      if (!cell.children.length) continue;
      const col = /^([A-Z])\d+$/.exec(cell.getAttribute("r"));
      const type = cell.getAttribute("t");
      if (!col || cell.querySelector("f") || ![null, "s", "inlineStr", "str", "n"].includes(type))
        throw Error("Use plain values in columns A–Z. Check row " + number);
      const raw = cell.querySelector("v")?.textContent.trim() ?? "";
      const value = type === "s" ? shared[raw] : type === "inlineStr" ? content(cell) : raw;
      if (value == null || value.length > 500) throw Error("Invalid text or more than 500 characters on row " + number);
      cells[col[1].charCodeAt(0) - 65] = value;
    }
    if (cells.some(Boolean)) rows.push({ number, cells });
    if (rows.length > maxRows + 1) throw Error("Maximum 500 data rows.");
  }
  return rows;
}

export async function readFile(file) {
  if (file.size > 2 * 1024 * 1024) throw Error("Maximum file size is 2 MB.");
  const buffer = await file.arrayBuffer();
  if (/\.csv$/i.test(file.name)) return csvRows(decoder.decode(buffer));
  if (/\.xlsx$/i.test(file.name)) return excelRows(buffer);
  throw Error("Choose an .xlsx or UTF-8 .csv file.");
}
