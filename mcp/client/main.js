const { app, BrowserWindow } = require('electron');
const path = require('path');
const WebSocket = require('ws');

let mainWindow;

function createWindow() {
    mainWindow = new BrowserWindow({
        width: 1000,
        height: 800,
        webPreferences: {
            preload: path.join(__dirname, 'preload.js'),
            nodeIntegration: false,
            contextIsolation: true
        }
    });

    mainWindow.loadFile('index.html');
}

// Cleanup function to delete retrieved files before exit
async function performCleanup() {
    return new Promise((resolve) => {
        try {
            const ws = new WebSocket('ws://localhost:8080');

            ws.on('open', () => {
                console.log('Sending cleanup command...');
                ws.send(JSON.stringify({ command: 'CLEANUP' }));
            });

            ws.on('message', (data) => {
                const response = JSON.parse(data);
                console.log('Cleanup response:', response);
                ws.close();
                resolve();
            });

            ws.on('error', (error) => {
                console.error('Cleanup WebSocket error:', error);
                resolve(); // Continue even if cleanup fails
            });

            // Timeout after 3 seconds
            setTimeout(() => {
                ws.close();
                resolve();
            }, 3000);

        } catch (error) {
            console.error('Cleanup error:', error);
            resolve(); // Continue even if cleanup fails
        }
    });
}

app.whenReady().then(() => {
    createWindow();

    app.on('activate', () => {
        if (BrowserWindow.getAllWindows().length === 0) {
            createWindow();
        }
    });
});

// Handle app quit with cleanup
app.on('before-quit', async (event) => {
    event.preventDefault();
    console.log('App closing - performing cleanup...');
    await performCleanup();
    console.log('Cleanup complete - exiting');
    app.exit(0);
});

app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') {
        // Cleanup will be triggered by before-quit
        app.quit();
    }
});
