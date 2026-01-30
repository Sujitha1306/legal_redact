const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
    // Basic exposure - logic will primarily be in renderer for WS
    // If needed, we can facilitate file system access here later
});
