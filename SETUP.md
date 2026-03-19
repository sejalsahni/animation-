# 3D Animation Project with Three.js, Flask Backend & Kubernetes

A full-stack web application featuring interactive 3D animations using Three.js, with a Python Flask backend and containerized deployment via Docker and Kubernetes.

## Project Structure

```
animation-/
├── frontend/
│   ├── index.html          # Main HTML page
│   └── main.js             # Three.js animation & API client
├── backend/
│   ├── app.py              # Flask API server
│   └── requirements.txt     # Python dependencies
├── Dockerfile.backend       # Backend container image
├── Dockerfile.frontend      # Frontend container image
├── docker-compose.yml       # Local development with Docker Compose
├── kubernetes-deployment.yaml # Kubernetes manifests
└── README.md               # This file
```

## Getting Started

### Option 1: Run Locally (No Docker)

**Backend:**
```bash
cd backend
pip install -r requirements.txt
python app.py
```
Backend runs on: `http://localhost:5000`

**Frontend:**
Open `frontend/index.html` directly in your browser (or serve with a local server):
```bash
cd frontend
python -m http.server 8000
# Open http://localhost:8000
```

### Option 2: Run with Docker Compose (Recommended for Local Development)

```bash
# Build and run both containers
docker-compose up --build

# Frontend: http://localhost
# Backend: http://localhost:5000/api
```

### Option 3: Deploy with Kubernetes

**Prerequisites:**
- Docker images built and pushed to registry
- Kubernetes cluster running (minikube, EKS, GKE, etc.)
- `kubectl` installed and configured

**Build and push Docker images:**
```bash
# Build backend image
docker build -f Dockerfile.backend -t your-registry/animation-backend:latest .
docker push your-registry/animation-backend:latest

# Build frontend image
docker build -f Dockerfile.frontend -t your-registry/animation-frontend:latest .
docker push your-registry/animation-frontend:latest
```

**Deploy to Kubernetes:**
```bash
# Update image references in kubernetes-deployment.yaml if needed
kubectl apply -f kubernetes-deployment.yaml

# Check status
kubectl get pods -n animation-app
kubectl get svc -n animation-app

# Get external IP for frontend
kubectl get svc frontend-service -n animation-app
```

## Features

### Frontend (Three.js)
- ✅ Interactive 3D cube animation
- ✅ Real-time frame counter
- ✅ Adjustable rotation speed slider
- ✅ Color picker for cube
- ✅ Backend connectivity status
- ✅ Responsive design
- ✅ Endless animation loop

### Backend (Flask)
- ✅ REST API endpoints
- ✅ Animation status tracking
- ✅ CORS enabled for frontend communication
- ✅ Health check endpoint
- ✅ Animation CRUD operations

### DevOps (Docker & Kubernetes)
- ✅ Docker containerization
- ✅ Docker Compose for local development
- ✅ Kubernetes deployment manifests
- ✅ Horizontal Pod Autoscaling (HPA)
- ✅ Resource limits and requests
- ✅ LoadBalancer service for frontend

## API Endpoints

### Health & Status
- `GET /api/health` - Health check
- `GET /api/animation/status` - Get animation status

### Animation Management
- `POST /api/animation/update` - Update animation data
- `POST /api/animation/add` - Add new animation
- `GET /api/animation/list` - List all animations
- `GET /api/animation/<id>` - Get specific animation
- `DELETE /api/animation/<id>` - Delete animation

## What is Kubernetes?

**Kubernetes** is a container orchestration platform that:
- **Automates deployment** of containerized applications
- **Manages scaling** - scales applications automatically based on demand
- **Handles updates & rollbacks** - deploys new versions safely
- **Self-heals** - restarts failed containers and replaces unhealthy nodes
- **Load balancing** - distributes traffic across multiple instances
- **Resource management** - efficiently allocates CPU and memory

### Key Kubernetes Concepts Used:
- **Deployment** - Manages replicas of your application
- **Service** - Exposes your application to network
- **Namespace** - Isolates resources
- **HorizontalPodAutoscaler** - Automatically scales pods based on metrics
- **ConfigMap/Secrets** - Manages configuration

## Technologies Used

- **Frontend:** HTML5, CSS3, JavaScript, Three.js
- **Backend:** Python 3.9, Flask, Flask-CORS
- **Containerization:** Docker
- **Orchestration:** Kubernetes
- **Web Server:** Nginx

## Development

### Adding New 3D Objects
Edit `frontend/main.js` to add more geometries:
```javascript
const geometry = new THREE.SphereGeometry(1, 32, 32);
// Or BoxGeometry, ConeGeometry, etc.
```

### Adding New API Endpoints
Edit `backend/app.py` and add new routes:
```python
@app.route('/api/new-endpoint', methods=['GET', 'POST'])
def new_endpoint():
    return jsonify({"message": "Hello"})
```

### Debugging
- **Frontend:** Open browser DevTools (F12)
- **Backend:** Check Flask logs in terminal
- **Docker:** `docker logs <container-id>`
- **Kubernetes:** `kubectl logs <pod-name> -n animation-app`

## License

MIT License

