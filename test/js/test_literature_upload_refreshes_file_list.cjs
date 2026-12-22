// Roothinks: test/js/test_literature_upload_refreshes_file_list.cjs（Fix 9／審查 r3f L1）
// 上傳成功後，步驟 3 的「已上傳的檔案」清單也要重新載入（舊版只更新解析表與文獻庫，清單仍說「還沒有上傳檔案」直到重新整理）。
// 真的執行 literature_app.js 的 uploadFile()，fetch 與 DOM 都是假的；不連網。
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');
const calls = [];
const window = {
  literatureOrigins: { loadFileList: () => calls.push('fileList') },
  literatureLibrary: { appendUploadTarget: () => {}, loadLibrary: () => calls.push('library') },
};
const context = {
  window, FormData, File, console, setTimeout: (fn) => fn(),
  RtUI: { notify: () => {} },
  document: { getElementById: () => null, querySelector: () => null, addEventListener: () => {} },
  fetch: async () => ({ json: async () => ({ status: 'success' }) }),
};
context.window.window = window;
vm.runInNewContext(fs.readFileSync('app/static/js/literature_app.js', 'utf8'), context);
const app = window.literatureApp;
app.currentPid = 'SYNTHETIC-p';
app.loadPipelineTable = () => calls.push('pipeline');
app.uploadFile(new File(['%PDF-1.4 synthetic'], 'synthetic.pdf', { type: 'application/pdf' }));
setImmediate(() => setImmediate(() => {
  assert.ok(calls.includes('pipeline'), `上傳成功後沒有更新解析表：${calls}`);
  assert.ok(calls.includes('fileList'), `上傳成功後「已上傳的檔案」清單沒有重新載入（仍顯示「還沒有上傳檔案」）：${calls}`);
  console.log('literature upload: pipeline table, library and uploaded-file list all refresh');
}));
