// Backend API configuration
const API_URL = 'http://localhost:5001/api';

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
camera.position.z = 5;

// Renderer setup
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(window.devicePixelRatio);
document.getElementById('canvas-container').appendChild(renderer.domElement);

// Create a sample 3D object
const geometry = new THREE.BoxGeometry(2, 2, 2);
const material = new THREE.MeshPhongMaterial({
    color: 0x00ff88,
    shininess: 100
});
const cube = new THREE.Mesh(geometry, material);
scene.add(cube);

// Add lighting
const ambientLight = new THREE.AmbientLight(0xffffff, 0.6);
scene.add(ambientLight);

const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8);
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

// Animation loop counter
let frameCount = 0;
let startTime = Date.now();
let rotationSpeed = 0.01;

// Backend communication
async function checkBackendHealth() {
    try {
        const response = await fetch(`${API_URL}/health`);
        const data = await response.json();
        document.getElementById('backend-status').textContent = `✓ Backend: Connected`;
        return true;
    } catch (error) {
        console.log('Backend not available yet');
        document.getElementById('backend-status').textContent = `✗ Backend: Offline`;
        return false;
    }
}

async function updateBackend() {
    try {
        await fetch(`${API_URL}/animation/update`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ frame_count: frameCount })
        });
    } catch (error) {
        console.log('Could not update backend');
    }
}

// UI Controls
document.getElementById('rotationSpeed').addEventListener('input', (e) => {
    rotationSpeed = parseFloat(e.target.value);
});

document.getElementById('updateColor').addEventListener('click', () => {
    const color = document.getElementById('colorPicker').value;
    const hexColor = color.replace('#', '0x');
    material.color.setHex(parseInt(hexColor));
});

document.getElementById('checkBackend').addEventListener('click', checkBackendHealth);

function animate() {
    // This creates an endless loop - the function calls itself continuously
    requestAnimationFrame(animate);

    frameCount++;
    const elapsedSeconds = (Date.now() - startTime) / 1000;

    // Rotate the cube with configurable speed
    cube.rotation.x += rotationSpeed;
    cube.rotation.y += rotationSpeed;

    // Update info display
    document.getElementById('frame-info').textContent = `Frame: ${frameCount} | Time: ${elapsedSeconds.toFixed(1)}s`;

    // Update backend every 30 frames
    if (frameCount % 30 === 0) {
        updateBackend();
    }

    renderer.render(scene, camera);
}

// Check backend connection on load
checkBackendHealth();

// Start the endless animation loop
animate();
