const statusDiv = document.getElementById('connectionStatus');
let ws;

function connect() {
    // Attempt connecting to the MCP Server
    // Note: When running in Docker, this might be localhost if mapped,
    // or the container IP. For "local desktop", localhost:8080 is standard.
    ws = new WebSocket('ws://localhost:8080');

    ws.onopen = () => {
        statusDiv.textContent = 'WebSocket Status: Connected';
        statusDiv.className = 'status connected';
        console.log('Connected to MCP Server');

        // Initial handshake
        ws.send(JSON.stringify({ command: 'HANDSHAKE', source: 'ElectronClient' }));

        // Fetch cases immediately after connection
        requestCases();
    };

    ws.onclose = () => {
        statusDiv.textContent = 'WebSocket Status: Disconnected (Retrying...)';
        statusDiv.className = 'status disconnected';
        setTimeout(connect, 3000);
    };

    ws.onerror = (error) => {
        console.error('WebSocket Error:', error);
    };

    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        console.log('Received:', data);

        if (data.cases) {
            updateCaseList(data.cases);
        }

        if (data.files) {
            updateFileList(data.files, data.caseName);
        }

        // Handle upload response
        if (data.result && data.result.redacted_path) {
            const statusDiv = document.getElementById('statusMessage');
            statusDiv.textContent = `✅ Upload successful! File redacted and stored: ${data.result.original_name}`;

            // Clear file input
            document.getElementById('fileInput').value = '';
            document.getElementById('uploadBtn').disabled = true;

            // Refresh file list for current case
            const caseSelect = document.getElementById('caseSelect');
            if (caseSelect.value) {
                requestFilesForCase(caseSelect.value);
            }
        }

        // Handle create case response
        if (data.caseCreated) {
            const statusDiv = document.getElementById('statusMessage');
            statusDiv.textContent = `✅ Case created: ${data.caseName}`;
            requestCases(); // Refresh case list
        }

        if (data.restoredPath) {
            const msg = `Retrieved: ${data.originalName}\nLocation: ${data.restoredPath}`;
            // alert(msg); // Optional: Use a modest notification
            document.getElementById('statusMessage').innerText += `\n[SUCCESS] ${msg}`;
        }

        if (data.status === "error") {
            const statusDiv = document.getElementById('statusMessage');
            statusDiv.textContent = `❌ Error: ${data.message}`;
        }
    };
}

function requestCases() {
    if (ws && ws.readyState === WebSocket.OPEN) {
        console.log("Requesting case list...");
        ws.send(JSON.stringify({ command: 'LIST_CASES' }));
    }
}

function updateCaseList(cases) {
    const select = document.getElementById('caseSelect');
    select.innerHTML = '<option value="" disabled selected>Select a Case</option>';

    cases.forEach(caseName => {
        const option = document.createElement('option');
        option.value = caseName;
        option.textContent = caseName;
        select.appendChild(option);
    });

    document.getElementById('statusMessage').textContent = `Loaded ${cases.length} cases. Select a case to view files.`;
}

function handleFileSelection() {
    const caseSelect = document.getElementById('caseSelect');
    const fileInput = document.getElementById('fileInput');
    const uploadBtn = document.getElementById('uploadBtn');

    // Enable button only if case selected and file selected
    if (caseSelect.value && fileInput.files.length > 0) {
        uploadBtn.disabled = false;
    } else {
        uploadBtn.disabled = true;
    }

    // Also trigger file list request if case changed
    if (caseSelect.value) {
        requestFilesForCase(caseSelect.value);
    }
}

function requestFilesForCase(caseName) {
    ws.send(JSON.stringify({ command: 'LIST_FILES', caseName: caseName }));
    document.getElementById('retrievalSection').style.display = 'block';
}

function updateFileList(files, caseName) {
    const listDiv = document.getElementById('fileList');
    listDiv.innerHTML = '';

    if (files.length === 0) {
        listDiv.innerHTML = '<p style="color: #888;">No redacted files in this case.</p>';
        return;
    }

    files.forEach(file => {
        const div = document.createElement('div');
        div.style.padding = '2px';

        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.value = file;
        checkbox.className = 'file-checkbox';
        checkbox.addEventListener('change', updateRetrieveButton);

        const label = document.createElement('label');
        label.textContent = ` ${file}`;

        div.appendChild(checkbox);
        div.appendChild(label);
        listDiv.appendChild(div);
    });
}

function updateRetrieveButton() {
    const checked = document.querySelectorAll('.file-checkbox:checked');
    const password = document.getElementById('passwordInput').value;
    const btn = document.getElementById('retrieveBtn');

    btn.disabled = !(checked.length > 0 && password.length > 0);
}

document.getElementById('passwordInput').addEventListener('input', updateRetrieveButton);

async function retrieveSelected() {
    const checked = document.querySelectorAll('.file-checkbox:checked');
    const password = document.getElementById('passwordInput').value;
    const caseName = document.getElementById('caseSelect').value;
    const statusDiv = document.getElementById('statusMessage');

    statusDiv.textContent = `Retrieving ${checked.length} files...`;

    // Sequential retrieval
    for (const cb of checked) {
        ws.send(JSON.stringify({
            command: 'RETRIEVE',
            fileName: cb.value,
            caseName: caseName,
            password: password
        }));
    }
}

document.getElementById('retrieveBtn').addEventListener('click', retrieveSelected);

async function uploadFile() {
    const fileInput = document.getElementById('fileInput');
    const caseSelect = document.getElementById('caseSelect');
    const statusDiv = document.getElementById('statusMessage');

    if (fileInput.files.length === 0 || !caseSelect.value) return;

    const file = fileInput.files[0];
    const caseName = caseSelect.value;

    statusDiv.textContent = "Processing... (Reading file)";

    try {
        const base64Data = await readFileAsBase64(file);

        statusDiv.textContent = "Processing... (Uploading & Redacting)";

        ws.send(JSON.stringify({
            command: 'UPLOAD',
            fileName: file.name,
            fileData: base64Data, // This sends only the base64 string part
            caseName: caseName
        }));

    } catch (err) {
        console.error("File Read Error:", err);
        statusDiv.textContent = "Error reading file.";
    }
}

function readFileAsBase64(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => {
            // result is "data:image/png;base64,....."
            // We need to strip the prefix
            const result = reader.result;
            const base64Part = result.split(',')[1];
            resolve(base64Part);
        };
        reader.onerror = reject;
        reader.readAsDataURL(file);
    });
}

function createNewCase() {
    const caseNumberInput = document.getElementById('newCaseNumber');
    const caseNumber = caseNumberInput.value;

    if (!caseNumber || caseNumber < 1) {
        document.getElementById('statusMessage').textContent = '❌ Please enter a valid case number';
        return;
    }

    const caseName = `case_${caseNumber}`;

    if (ws && ws.readyState === WebSocket.OPEN) {
        document.getElementById('statusMessage').textContent = `Creating ${caseName}...`;
        ws.send(JSON.stringify({
            command: 'CREATE_CASE',
            caseName: caseName
        }));
        caseNumberInput.value = '';
    }
}

document.getElementById('createCaseBtn').addEventListener('click', createNewCase);
document.getElementById('refreshCasesBtn').addEventListener('click', requestCases);
// Note: handleFileSelection handles both caseSelect and fileInput changes,
// but we need to ensure we don't double-trigger. 
// For case select, we want to update file list AND enable upload button check.
document.getElementById('caseSelect').addEventListener('change', handleFileSelection);
document.getElementById('fileInput').addEventListener('change', handleFileSelection);
document.getElementById('uploadBtn').addEventListener('click', uploadFile);

connect();
