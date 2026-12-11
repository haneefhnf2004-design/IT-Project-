const { contextBridge, ipcRenderer } = require('electron');

// Deliberately expose only the four window controls required by the renderer.
// No arbitrary IPC channel or Node API is available to the page.
const windowControls = Object.freeze({
    minimize: () => ipcRenderer.send('window-minimize'),
    maximize: () => ipcRenderer.send('window-maximize'),
    show: () => ipcRenderer.send('window-show'),
    close: () => ipcRenderer.send('window-close'),
});

const session = Object.freeze({
    getToken: () => ipcRenderer.invoke('nexora-session-token'),
});

contextBridge.exposeInMainWorld('nexora', Object.freeze({ windowControls, session }));
