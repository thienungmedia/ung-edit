const test = require("node:test"), assert = require("node:assert"), P = require("../lib/prompt.js");
test("câu hỏi của Claude: chỉ nhận đúng dạng, tối đa 3 câu, 5 lựa chọn", () => {
  assert.deepEqual(P.asks([{ q: " Giá  nào? ", options: ["3,85 tỷ", "3,85 tỷ", "", 5, "4 tỷ"] }]), [{ q: "Giá nào?", options: ["3,85 tỷ", "4 tỷ"] }]);
  assert.equal(P.asks(Array(9).fill({ q: "a", options: Array.from({ length: 9 }, (_, i) => "x" + i) })).length, 3); assert.equal(P.asks([{ q: "a", options: Array.from({ length: 9 }, (_, i) => "x" + i) }])[0].options.length, 5);
  const ok = [{ q: "Chữ nào?", options: ["A", "B"] }]; for (const x of [{ questions: [{ question: "Chữ nào?", options: ["A", { label: "B" }] }] }, { question: "Chữ nào?", options: ["A", "B"] }]) assert.deepEqual(P.asks(x), ok); // các dạng Claude từng tự ghi
  for (const x of [null, {}, "a", [null], [{ q: 5 }], [{ options: ["a"] }]]) assert.deepEqual(P.asks(x), []);
});
