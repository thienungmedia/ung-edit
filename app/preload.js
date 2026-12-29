const { contextBridge, ipcRenderer, webUtils } = require("electron");
const call = async (ch, ...a) => { const r = await ipcRenderer.invoke("ung", ch, ...a); if (r?.error) throw new Error(r.error); return r?.value; };
contextBridge.exposeInMainWorld("ung", { call, on: (fn) => ipcRenderer.on("ung", (_e, m) => fn(m)), pathOf: (f) => webUtils.getPathForFile(f), platform: process.platform });
