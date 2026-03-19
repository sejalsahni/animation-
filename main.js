// Backend API configuration
const API_URL = 'http://localhost:5001/api';

let frameCount = 0;
let lastBackendUpdate = 0;
let backendStatusText = 'Checking backend...';
let numCubes = 16;
let radius = 6;
let baseRotationSpeed = 0.02;
let currentColorHex = '#00ff88';
const userId = getOrCreateUserId();

function getOrCreateUserId() {
    const storageKey = 'animation_user_id';
    const existing = window.localStorage.getItem(storageKey);
    if (existing) {
        return existing;
    }

    const generated = `user_${Date.now()}_${Math.floor(Math.random() * 100000)}`;
    window.localStorage.setItem(storageKey, generated);
    return generated;
}

async function checkBackendHealth() {
    try {
        const response = await fetch(`${API_URL}/health`);
        await response.json();
        backendStatusText = 'Backend: Connected';
        lastBackendUpdate = Date.now();
    } catch (err) {
        backendStatusText = 'Backend: Offline';
    }
}

async function updateBackend() {
    try {
        await fetch(`${API_URL}/animation/update`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ frame_count: frameCount })
        });
        lastBackendUpdate = Date.now();
    } catch (err) {
        // keep silent in UI, just log
        console.log('Could not update backend');
    }
}

// Scene setup
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x1a1a1a);

// Camera setup
const camera = new THREE.PerspectiveCamera(
    75,
    window.innerWidth / window.innerHeight,
    0.1,
    1000
);
camera.position.z = 10;

// Renderer setup
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(window.devicePixelRatio);
document.getElementById('canvas-container').appendChild(renderer.domElement);

// Create multiple cubes arranged in a circle
const cubes = [];

function clearCubes() {
    while (cubes.length > 0) {
        const cube = cubes.pop();
        scene.remove(cube);
    }
}

function createCubes() {
    clearCubes();

    for (let i = 0; i < numCubes; i++) {
        const size = 0.6;
        const geometry = new THREE.BoxGeometry(size, size, size);
        const material = new THREE.MeshPhongMaterial({
            color: new THREE.Color(currentColorHex),
            shininess: 80
        });
        const cube = new THREE.Mesh(geometry, material);

        const angle = (i / numCubes) * Math.PI * 2;
        cube.position.x = Math.cos(angle) * radius;
        cube.position.z = Math.sin(angle) * radius;
        cube.position.y = 0;

        cube.rotationSpeedX = baseRotationSpeed + (Math.random() - 0.5) * 0.01;
        cube.rotationSpeedY = baseRotationSpeed + (Math.random() - 0.5) * 0.01;

        cubes.push(cube);
        scene.add(cube);
    }
}

createCubes();

// Add lighting
const ambientLight = new THREE.AmbientLight(0xffffff, 0.5);
scene.add(ambientLight);

const directionalLight = new THREE.DirectionalLight(0xffffff, 0.9);
directionalLight.position.set(5, 10, 7);
scene.add(directionalLight);

// Handle window resize
window.addEventListener('resize', () => {
    const width = window.innerWidth;
    const height = window.innerHeight;
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height);
});

async function likeCurrentConfig() {
    const likeStatusEl = document.getElementById('like-status');
    if (likeStatusEl) {
        likeStatusEl.textContent = 'Saving...';
        likeStatusEl.style.color = '#cccccc';
    }

    const payload = {
        user_id: userId,
        num_cubes: numCubes,
        primary_color_hex: currentColorHex,
        rotation_speed: baseRotationSpeed,
        frame_count: frameCount
    };

    try {
        const response = await fetch(`${API_URL}/likes`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!response.ok) {
            throw new Error(`Request failed with ${response.status}`);
        }

        if (likeStatusEl) {
            likeStatusEl.textContent = 'Saved!';
            likeStatusEl.style.color = '#00ff88';
        }
    } catch (err) {
        console.log('Could not save like', err);
        if (likeStatusEl) {
            likeStatusEl.textContent = 'Error saving like';
            likeStatusEl.style.color = '#ff6666';
        }
    }
}

async function loadPreference() {
    const likeStatusEl = document.getElementById('like-status');
    if (likeStatusEl) {
        likeStatusEl.textContent = 'Loading preference...';
        likeStatusEl.style.color = '#cccccc';
    }

    try {
        const response = await fetch(`${API_URL}/preferences/load`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: userId,
                num_cubes: numCubes,
                primary_color_hex: currentColorHex
            })
        });

        if (!response.ok) {
            throw new Error(`Request failed with ${response.status}`);
        }

        const data = await response.json();
        const preference = data.preference || {};

        if (typeof preference.suggested_num_cubes === 'number' && preference.suggested_num_cubes >= 1 && preference.suggested_num_cubes <= 64) {
            numCubes = preference.suggested_num_cubes;
            if (numCubesInput) {
                numCubesInput.value = String(numCubes);
            }
            createCubes();
        }

        if (typeof preference.suggested_primary_color_hex === 'string') {
            currentColorHex = preference.suggested_primary_color_hex;
            if (colorPickerInput) {
                colorPickerInput.value = currentColorHex;
            }
            cubes.forEach((cube) => {
                cube.material.color.set(currentColorHex);
            });
        }

        if (likeStatusEl) {
            if (data.dataset_size > 0) {
                likeStatusEl.textContent = `Loaded ${data.source} preference`;
                likeStatusEl.style.color = '#00ff88';
            } else {
                likeStatusEl.textContent = 'No saved preference yet';
                likeStatusEl.style.color = '#ffcc66';
            }
        }
    } catch (err) {
        console.log('Could not load preference', err);
        if (likeStatusEl) {
            likeStatusEl.textContent = 'Error loading preference';
            likeStatusEl.style.color = '#ff6666';
        }
    }
}

async function loadNextBestPreference() {
    const likeStatusEl = document.getElementById('like-status');
    if (likeStatusEl) {
        likeStatusEl.textContent = 'Loading ML next best...';
        likeStatusEl.style.color = '#cccccc';
    }

    try {
        const response = await fetch(`${API_URL}/preferences/next-best`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                num_cubes: numCubes,
                primary_color_hex: currentColorHex,
                rotation_speed: baseRotationSpeed,
            })
        });

        const payload = await response.json();
        if (!response.ok) {
            const msg = payload && payload.message ? payload.message : `Request failed with ${response.status}`;
            throw new Error(msg);
        }

        const nextBest = payload.next_best || {};
        if (typeof nextBest.suggested_num_cubes === 'number' && nextBest.suggested_num_cubes >= 1 && nextBest.suggested_num_cubes <= 64) {
            numCubes = nextBest.suggested_num_cubes;
            if (numCubesInput) {
                numCubesInput.value = String(numCubes);
            }
            createCubes();
        }

        if (typeof nextBest.suggested_primary_color_hex === 'string') {
            currentColorHex = nextBest.suggested_primary_color_hex;
            if (colorPickerInput) {
                colorPickerInput.value = currentColorHex;
            }
            cubes.forEach((cube) => {
                cube.material.color.set(currentColorHex);
            });
        }

        if (likeStatusEl) {
            likeStatusEl.textContent = 'Applied next best ML recommendation';
            likeStatusEl.style.color = '#00ff88';
        }
    } catch (err) {
        console.log('Could not load ML next best preference', err);
        if (likeStatusEl) {
            likeStatusEl.textContent = `ML unavailable: ${err.message}`;
            likeStatusEl.style.color = '#ff6666';
        }
    }
}

const numCubesInput = document.getElementById('numCubes');
if (numCubesInput) {
    numCubesInput.addEventListener('change', (event) => {
        const parsed = parseInt(event.target.value, 10);
        if (!Number.isNaN(parsed) && parsed >= 1 && parsed <= 64) {
            numCubes = parsed;
            createCubes();
        }
    });
}

const colorPickerInput = document.getElementById('colorPicker');
if (colorPickerInput) {
    colorPickerInput.addEventListener('input', (event) => {
        currentColorHex = event.target.value;
        cubes.forEach((cube) => {
            cube.material.color.set(currentColorHex);
        });
    });
}

const likeButton = document.getElementById('likeConfig');
if (likeButton) {
    likeButton.addEventListener('click', likeCurrentConfig);
}

const loadPreferenceButton = document.getElementById('loadPreference');
if (loadPreferenceButton) {
    loadPreferenceButton.addEventListener('click', loadPreference);
}

const loadNextBestButton = document.getElementById('loadNextBest');
if (loadNextBestButton) {
    loadNextBestButton.addEventListener('click', loadNextBestPreference);
}

// Animation loop
function animate() {
    requestAnimationFrame(animate);

    frameCount++;

    cubes.forEach((cube, index) => {
        cube.rotation.x += cube.rotationSpeedX;
        cube.rotation.y += cube.rotationSpeedY;

        const time = Date.now() * 0.001;
        cube.position.y = Math.sin(time + index) * 0.5;
    });

    // periodically send updates to backend (every 30 frames)
    if (frameCount % 30 === 0) {
        updateBackend();
    }

    // update on-screen info text
    const infoEl = document.getElementById('info');
    if (infoEl) {
        const seconds = (Date.now() - lastBackendUpdate) / 1000;
        infoEl.innerHTML = `
            <h2>Three.js 3D Model</h2>
            <p>Use mouse to interact with the scene</p>
            <p style="font-size: 12px; margin-top: 8px;">
                Frame: ${frameCount}<br>
                Cubes: ${numCubes}<br>
                Color: ${currentColorHex}<br>
                ${backendStatusText}<br>
                Last backend update: ${lastBackendUpdate ? seconds.toFixed(1) + 's ago' : 'n/a'}
            </p>
        `;
    }

    renderer.render(scene, camera);
}

checkBackendHealth();
loadPreference();
animate();
