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

function animate() {
    // This creates an endless loop - the function calls itself continuously
    requestAnimationFrame(animate);

    frameCount++;
    const elapsedSeconds = (Date.now() - startTime) / 1000;

    // Rotate the cube
    cube.rotation.x += 0.01;
    cube.rotation.y += 0.01;

    // Update info display with frame and time info
    document.getElementById('info').innerHTML = `
        <h2>Three.js 3D Model</h2>
        <p>Use mouse to interact with the scene</p>
        <p style="font-size: 12px; margin-top: 10px;">
            Frame: ${frameCount}<br>
            Time: ${elapsedSeconds.toFixed(1)}s
        </p>
    `;

    renderer.render(scene, camera);
}

// Start the endless animation loop
animate();

