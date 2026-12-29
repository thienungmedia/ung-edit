const test = require("node:test"), assert = require("node:assert"), fs = require("node:fs"), path = require("node:path");
test("tên file app chỉ dùng chữ không dấu (có dấu là app sập khi mở trên Mac)", () => {
  const r = path.join(__dirname, ".."), y = fs.readFileSync(path.join(r, "electron-builder.yml"), "utf8"), n = /^productName: (.*?)(\s+#.*)?$/m.exec(y)[1];
  for (const x of [n, require("../package.json").productName]) assert.match(x, /^[\x20-\x7e]+$/);
});
