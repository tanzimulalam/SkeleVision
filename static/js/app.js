/**
 * SkeleVision — Scanner Application Logic v3.0
 * Includes: BoneViewer3D, SettingsModal, ChatWidget, BoneScanner
 */

/* ============================================================
   3D BONE VIEWER — Three.js rotating model (r128 globals)
   ============================================================ */
class BoneViewer3D {
    constructor() {
        this.container  = document.getElementById('bone-3d-canvas');
        this.loadingEl  = document.getElementById('bone-3d-loading');
        this.noModelEl  = document.getElementById('bone-3d-nomodel');
        this.labelEl    = document.getElementById('bone-3d-name-label');

        this.scene      = null;
        this.camera     = null;
        this.renderer   = null;
        this.currentObj = null;
        this._animId    = null;
        this._ready     = false;
        this._pendingName = null;  // queued load if Three.js not ready yet

        // Interactive controls
        this.isDragging = false;
        this.lastMouseX = 0;
        this.lastMouseY = 0;
        this.baseRotationX = 0;
        this.baseRotationY = 0;
        this.autoRotate = true;
        this.hoverScale = 1.0;
        this.baseZoom = 3.2;
        this.currentZoom = 3.2;
        this.lights = [];  // Store lights for cleanup

        // Defer init to next frame so container has dimensions
        requestAnimationFrame(() => this._init());
    }

    _init() {
        if (!this.container || typeof THREE === 'undefined') return;
        const w = this.container.offsetWidth  || 300;
        const h = this.container.offsetHeight || 230;

        // Scene
        this.scene = new THREE.Scene();

        // Camera
        this.camera = new THREE.PerspectiveCamera(42, w / h, 0.01, 1000);
        this.camera.position.set(0, 0, 3.2);

        // Renderer (transparent background — panel shows through)
        this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
        this.renderer.setSize(w, h);
        this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        this.renderer.setClearColor(0x000000, 0);
        this.container.appendChild(this.renderer.domElement);

        // Lighting — biotech coloured
        const ambient = new THREE.AmbientLight(0xffffff, 0.4);
        this.scene.add(ambient);
        this.lights.push(ambient);

        const key = new THREE.DirectionalLight(0x00e5ff, 1.0);  // cyan key
        key.position.set(3, 4, 3);
        this.scene.add(key);
        this.lights.push(key);

        const fill = new THREE.DirectionalLight(0x9d4edd, 0.7); // violet fill
        fill.position.set(-3, -2, -2);
        this.scene.add(fill);
        this.lights.push(fill);

        const rim = new THREE.PointLight(0xffffff, 0.4);
        rim.position.set(0, 3, -3);
        this.scene.add(rim);
        this.lights.push(rim);

        this._ready = true;
        this._animate();
        this._setupControls();

        // Resize
        new ResizeObserver(() => {
            if (!this.renderer || !this.camera) return;
            const cw = this.container.offsetWidth;
            const ch = this.container.offsetHeight;
            this.camera.aspect = cw / ch;
            this.camera.updateProjectionMatrix();
            this.renderer.setSize(cw, ch);
        }).observe(this.container);

        // Load pending bone if one was queued before init
        if (this._pendingName) {
            this.loadBone(this._pendingName);
            this._pendingName = null;
        }
    }

    _animate() {
        this._animId = requestAnimationFrame(() => this._animate());
        if (this.currentObj) {
            // Get the root object (handle groups)
            const rootObj = this._getRootObject(this.currentObj);
            
            // Apply auto-rotation if enabled
            if (this.autoRotate) {
                this.baseRotationY += 0.007;
                this.baseRotationX = Math.sin(Date.now() * 0.0004) * 0.08;
            }
            
            // Apply rotation (manual or auto)
            rootObj.rotation.y = this.baseRotationY;
            rootObj.rotation.x = this.baseRotationX;
            
            // Apply hover scale
            const baseScale = rootObj.userData.baseScale || 1.0;
            rootObj.scale.setScalar(baseScale * this.hoverScale);
            
            // Update camera zoom
            this.camera.position.z = this.currentZoom;
        }
        this.renderer?.render(this.scene, this.camera);
    }

    _getRootObject(obj) {
        // For OBJ files loaded as groups, we need to rotate the group, not individual meshes
        // Check if object has children and is a group
        if (obj.children && obj.children.length > 0 && obj.type === 'Group') {
            return obj;
        }
        return obj;
    }

    loadBone(boneName) {
        if (!this._ready) {
            this._pendingName = boneName;  // will load after _init()
            return;
        }

        // Clear all non-light objects from scene
        this._clearScene();

        // Reset interactive state
        this.baseRotationX = 0;
        this.baseRotationY = 0;
        this.hoverScale = 1.0;
        this.currentZoom = this.baseZoom;
        this.autoRotate = true;

        this._setState('loading');
        if (this.labelEl) this.labelEl.textContent = boneName;

        // Generate possible filenames: exact name, then sanitized
        const candidates = [
            boneName,
            boneName.replace(/[&]/g, 'and').replace(/\s+/g, '_'),
            boneName.toLowerCase().replace(/[^a-z0-9]/g, '_'),
        ];

        const tryLoad = (nameList, extList) => {
            if (!nameList.length) {
                this._setState('nomodel');
                return;
            }
            if (!extList.length) {
                tryLoad(nameList.slice(1), ['.obj', '.stl']);
                return;
            }
            const name = nameList[0];
            const ext  = extList[0];
            const url  = `/static/bones/${encodeURIComponent(name)}${ext}`;

            if (ext === '.obj') {
                const loader = new THREE.OBJLoader();
                loader.load(url,
                    (obj) => this._onObject(obj),
                    undefined,
                    () => tryLoad(nameList, extList.slice(1))  // try next ext
                );
            } else {
                const loader = new THREE.STLLoader();
                loader.load(url,
                    (geo) => this._onGeometry(geo),
                    undefined,
                    () => tryLoad(nameList.slice(1), ['.obj', '.stl'])  // next name
                );
            }
        };

        tryLoad(candidates, ['.obj', '.stl']);
    }

    _boneMaterial() {
        return new THREE.MeshPhongMaterial({
            color:             0xddc8a0,  // ivory bone
            emissive:          0x3d1070,  // violet glow
            emissiveIntensity: 0.18,
            shininess:         90,
            specular:          new THREE.Color(0x00e5ff).multiplyScalar(0.4),
        });
    }

    _onGeometry(geo) {
        geo.computeVertexNormals();
        const mesh = new THREE.Mesh(geo, this._boneMaterial());
        this._placeModel(mesh);
    }

    _onObject(obj) {
        const mat = this._boneMaterial();
        obj.traverse(c => { if (c.isMesh) c.material = mat; });
        this._placeModel(obj);
    }

    _placeModel(obj) {
        const box    = new THREE.Box3().setFromObject(obj);
        const center = box.getCenter(new THREE.Vector3());
        const size   = box.getSize(new THREE.Vector3());
        const maxDim = Math.max(size.x, size.y, size.z) || 1;
        const scale  = 2.2 / maxDim;
        
        // Reset rotation and position first
        obj.rotation.set(0, 0, 0);
        obj.position.set(0, 0, 0);
        obj.scale.setScalar(scale);
        
        // Center the model at origin by subtracting the center
        obj.position.sub(center.multiplyScalar(scale));
        
        // Ensure the root object is properly set up for rotation
        const rootObj = this._getRootObject(obj);
        rootObj.rotation.set(0, 0, 0);
        
        // Store base scale for hover effect
        rootObj.userData.baseScale = scale;
        
        this.scene.add(obj);
        this.currentObj = obj;
        this._setState('visible');
    }

    _clearScene() {
        if (!this.scene) return;
        
        // Remove all objects except lights
        const objectsToRemove = [];
        this.scene.traverse((child) => {
            // Keep lights, remove everything else
            if (!(child instanceof THREE.Light) && child !== this.scene) {
                objectsToRemove.push(child);
            }
        });
        
        objectsToRemove.forEach(obj => {
            this.scene.remove(obj);
            // Dispose geometry and materials if they exist
            if (obj.geometry) obj.geometry.dispose();
            if (obj.material) {
                if (Array.isArray(obj.material)) {
                    obj.material.forEach(mat => mat.dispose());
                } else {
                    obj.material.dispose();
                }
            }
        });
        
        this.currentObj = null;
    }

    _setupControls() {
        if (!this.renderer || !this.renderer.domElement) return;
        
        const canvas = this.renderer.domElement;
        
        // Mouse events
        canvas.addEventListener('mousedown', (e) => this._onMouseDown(e));
        canvas.addEventListener('mousemove', (e) => this._onMouseMove(e));
        canvas.addEventListener('mouseup', () => this._onMouseUp());
        canvas.addEventListener('mouseleave', () => this._onMouseUp());
        canvas.addEventListener('wheel', (e) => this._onWheel(e), { passive: false });
        canvas.addEventListener('mouseenter', () => this._onMouseEnter());
        canvas.addEventListener('mouseleave', () => this._onMouseLeave());
        
        // Touch events
        canvas.addEventListener('touchstart', (e) => this._onTouchStart(e), { passive: false });
        canvas.addEventListener('touchmove', (e) => this._onTouchMove(e), { passive: false });
        canvas.addEventListener('touchend', () => this._onTouchEnd());
        
        // Update cursor style
        canvas.style.cursor = 'grab';
    }

    _onMouseDown(e) {
        if (!this.currentObj) return;
        this.isDragging = true;
        this.autoRotate = false;
        this.lastMouseX = e.clientX;
        this.lastMouseY = e.clientY;
        if (this.renderer && this.renderer.domElement) {
            this.renderer.domElement.style.cursor = 'grabbing';
        }
    }

    _onMouseMove(e) {
        if (!this.isDragging || !this.currentObj) return;
        
        const deltaX = e.clientX - this.lastMouseX;
        const deltaY = e.clientY - this.lastMouseY;
        
        // Rotate around Y axis (horizontal drag)
        this.baseRotationY += deltaX * 0.01;
        // Rotate around X axis (vertical drag)
        this.baseRotationX -= deltaY * 0.01;
        
        // Clamp X rotation to prevent flipping
        this.baseRotationX = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, this.baseRotationX));
        
        this.lastMouseX = e.clientX;
        this.lastMouseY = e.clientY;
    }

    _onMouseUp() {
        if (this.isDragging) {
            this.isDragging = false;
            // Resume auto-rotation after a delay
            setTimeout(() => {
                if (!this.isDragging) {
                    this.autoRotate = true;
                }
            }, 2000);
        }
        if (this.renderer && this.renderer.domElement) {
            this.renderer.domElement.style.cursor = 'grab';
        }
    }

    _onMouseEnter() {
        if (this.currentObj) {
            this.hoverScale = 1.15;
        }
    }

    _onMouseLeave() {
        this.hoverScale = 1.0;
        this._onMouseUp();
    }

    _onWheel(e) {
        if (!this.currentObj) return;
        e.preventDefault();
        
        const zoomSpeed = 0.1;
        const delta = e.deltaY > 0 ? zoomSpeed : -zoomSpeed;
        this.currentZoom = Math.max(1.5, Math.min(6.0, this.currentZoom + delta));
    }

    _onTouchStart(e) {
        if (!this.currentObj || e.touches.length === 0) return;
        e.preventDefault();
        
        if (e.touches.length === 1) {
            // Single touch - rotate
            this.isDragging = true;
            this.autoRotate = false;
            this.lastMouseX = e.touches[0].clientX;
            this.lastMouseY = e.touches[0].clientY;
        } else if (e.touches.length === 2) {
            // Two touches - zoom
            const touch1 = e.touches[0];
            const touch2 = e.touches[1];
            this._touchDistance = Math.hypot(
                touch2.clientX - touch1.clientX,
                touch2.clientY - touch1.clientY
            );
        }
    }

    _onTouchMove(e) {
        if (!this.currentObj) return;
        e.preventDefault();
        
        if (e.touches.length === 1 && this.isDragging) {
            // Single touch drag - rotate
            const deltaX = e.touches[0].clientX - this.lastMouseX;
            const deltaY = e.touches[0].clientY - this.lastMouseY;
            
            this.baseRotationY += deltaX * 0.01;
            this.baseRotationX -= deltaY * 0.01;
            this.baseRotationX = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, this.baseRotationX));
            
            this.lastMouseX = e.touches[0].clientX;
            this.lastMouseY = e.touches[0].clientY;
        } else if (e.touches.length === 2 && this._touchDistance) {
            // Two touches - zoom
            const touch1 = e.touches[0];
            const touch2 = e.touches[1];
            const distance = Math.hypot(
                touch2.clientX - touch1.clientX,
                touch2.clientY - touch1.clientY
            );
            const delta = (this._touchDistance - distance) * 0.01;
            this.currentZoom = Math.max(1.5, Math.min(6.0, this.currentZoom + delta));
            this._touchDistance = distance;
        }
    }

    _onTouchEnd() {
        this.isDragging = false;
        this._touchDistance = null;
        setTimeout(() => {
            if (!this.isDragging) {
                this.autoRotate = true;
            }
        }, 2000);
    }

    _setState(state) {
        const l = this.loadingEl;
        const n = this.noModelEl;
        if (state === 'loading') {
            l?.classList.remove('hidden');
            n?.classList.add('hidden');
        } else if (state === 'nomodel') {
            l?.classList.add('hidden');
            n?.classList.remove('hidden');
        } else {   // 'visible'
            l?.classList.add('hidden');
            n?.classList.add('hidden');
        }
    }
}

/* ============================================================
   SETTINGS MODAL — stores Gemini API key in localStorage
   ============================================================ */
class SettingsModal {
    constructor() {
        this.KEY = 'sv_gemini_api_key';
        this.overlay  = document.getElementById('settings-overlay');
        this.closeBtn = document.getElementById('settings-modal-close');
        this.input    = document.getElementById('api-key-input');
        this.toggle   = document.getElementById('key-toggle-btn');
        this.saveBtn  = document.getElementById('settings-save-btn');
        this.clearBtn = document.getElementById('settings-clear-btn');
        this.status   = document.getElementById('settings-status');

        this._wire();
        this._loadKey();
    }

    getKey() {
        return localStorage.getItem(this.KEY) || '';
    }

    open() {
        if (this.overlay) this.overlay.classList.add('open');
        if (this.input)   this.input.focus();
    }

    close() {
        if (this.overlay) this.overlay.classList.remove('open');
    }

    _loadKey() {
        const k = this.getKey();
        if (k && this.input) this.input.value = k;
    }

    _wire() {
        this.closeBtn?.addEventListener('click', () => this.close());
        this.overlay?.addEventListener('click', (e) => {
            if (e.target === this.overlay) this.close();
        });
        this.toggle?.addEventListener('click', () => {
            if (!this.input) return;
            this.input.type = this.input.type === 'password' ? 'text' : 'password';
        });
        this.saveBtn?.addEventListener('click', () => {
            const val = (this.input?.value || '').trim();
            if (!val) {
                this._setStatus('Please enter a key.', false);
                return;
            }
            localStorage.setItem(this.KEY, val);
            this._setStatus('✓ Key saved!', true);
            setTimeout(() => this.close(), 900);
        });
        this.clearBtn?.addEventListener('click', () => {
            localStorage.removeItem(this.KEY);
            if (this.input) this.input.value = '';
            this._setStatus('Key cleared.', false);
        });
        // Enter to save
        this.input?.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') this.saveBtn?.click();
        });
    }

    _setStatus(msg, ok) {
        if (!this.status) return;
        this.status.textContent = msg;
        this.status.className = `settings-status ${ok ? 'ok' : 'err'}`;
    }
}

/* ============================================================
   CHAT WIDGET — floating chat panel over the video
   ============================================================ */
class ChatWidget {
    constructor(settings) {
        this.settings = settings;
        this.currentBone = null;

        this.panel       = document.getElementById('chat-panel');
        this.toggleBtn   = document.getElementById('chat-toggle-btn');
        this.closeBtn    = document.getElementById('chat-close-btn');
        this.minimizeBtn = document.getElementById('chat-minimize-btn');
        this.clearBtn    = document.getElementById('chat-clear-btn');
        this.dragHandle  = document.getElementById('chat-drag-handle');
        this.messages    = document.getElementById('chat-messages');
        this.input       = document.getElementById('chat-input');
        this.sendBtn     = document.getElementById('chat-send-btn');
        this.boneCtx     = document.getElementById('chat-bone-ctx');
        this.badge       = document.getElementById('chat-btn-badge');
        this.cluster     = document.getElementById('float-btn-cluster');

        this.isOpen      = false;
        this.isBusy      = false;
        this.isMinimized = false;
        this._dragState  = null;   // active drag context

        this._wire();
        this._makeDraggable();
    }

    setBone(bone) {
        this.currentBone = bone;
        if (this.boneCtx) {
            this.boneCtx.textContent = bone
                ? `Bone: ${bone.name} (${bone.scientific_name || '—'})`
                : 'No bone selected';
        }
        if (this.badge) this.badge.style.display = bone ? 'block' : 'none';
    }

    open() {
        this.isOpen = true;
        this.panel?.classList.add('open');
        if (this.cluster) this.cluster.style.display = 'none';
        if (!this.isMinimized) this.input?.focus();
    }

    close() {
        this.isOpen = false;
        this.panel?.classList.remove('open');
        if (this.cluster) this.cluster.style.display = 'flex';
    }

    minimize() {
        this.isMinimized = !this.isMinimized;
        this.panel?.classList.toggle('minimized', this.isMinimized);
        if (this.minimizeBtn) {
            this.minimizeBtn.textContent = this.isMinimized ? '▢' : '—';
            this.minimizeBtn.title = this.isMinimized ? 'Expand' : 'Minimize';
        }
        if (!this.isMinimized) this.input?.focus();
    }

    clearMessages() {
        if (!this.messages) return;
        this.messages.innerHTML = `
            <div class="chat-welcome">
                <div class="chat-welcome-icon">🦴</div>
                <p>Conversation cleared. Ask me anything about the detected bone!</p>
            </div>`;
    }

    _wire() {
        this.toggleBtn?.addEventListener('click',   () => this.open());
        this.closeBtn?.addEventListener('click',    () => this.close());
        this.minimizeBtn?.addEventListener('click', () => this.minimize());
        this.clearBtn?.addEventListener('click',    () => this.clearMessages());
        this.sendBtn?.addEventListener('click',     () => this._send());
        this.input?.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); this._send(); }
        });
        // Double-click header to restore when minimized
        this.dragHandle?.addEventListener('dblclick', (e) => {
            if (!e.target.closest('button') && this.isMinimized) this.minimize();
        });
    }

    /* ---- Drag-to-move ---- */
    _makeDraggable() {
        if (!this.dragHandle || !this.panel) return;

        this.dragHandle.addEventListener('mousedown', (e) => {
            if (e.target.closest('button')) return;  // ignore button clicks
            e.preventDefault();

            // Capture position
            const rect = this.panel.getBoundingClientRect();
            // Switch from bottom/right to explicit left/top so dragging doesn't jump
            this.panel.style.right  = 'auto';
            this.panel.style.bottom = 'auto';
            this.panel.style.left   = rect.left + 'px';
            this.panel.style.top    = rect.top  + 'px';
            // Suppress transition during drag
            this.panel.style.transition = 'opacity 0.22s ease';

            this._dragState = {
                startX: e.clientX,
                startY: e.clientY,
                startL: rect.left,
                startT: rect.top,
            };
        });

        document.addEventListener('mousemove', (e) => {
            if (!this._dragState) return;
            const { startX, startY, startL, startT } = this._dragState;
            const pw = this.panel.offsetWidth;
            const ph = this.panel.offsetHeight;
            const newL = Math.max(0, Math.min(window.innerWidth  - pw, startL + e.clientX - startX));
            const newT = Math.max(0, Math.min(window.innerHeight - ph, startT + e.clientY - startY));
            this.panel.style.left = newL + 'px';
            this.panel.style.top  = newT + 'px';
        });

        document.addEventListener('mouseup', () => {
            if (!this._dragState) return;
            this._dragState = null;
            // Restore transition
            this.panel.style.transition = 'transform 0.28s cubic-bezier(.34,1.56,.64,1), opacity 0.22s ease';
        });
    }

    async _send() {
        const text = (this.input?.value || '').trim();
        if (!text || this.isBusy) return;

        const apiKey = this.settings.getKey();
        if (!apiKey) {
            this._addMsg('error', '⚙️ No API key set. Click the gear icon to add your Gemini API key.');
            return;
        }

        this.input.value = '';
        this._addMsg('user', text);
        this._setInputState(true);

        const typingEl = this._addTyping();

        try {
            const res = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: text,
                    bone_name: this.currentBone?.name || 'unknown',
                    bone_context: this._buildBoneContext(),
                    api_key: apiKey,
                }),
                signal: AbortSignal.timeout(25000),
            });

            typingEl.remove();
            const data = await res.json();

            if (res.ok && data.response) {
                this._addMsg('ai', data.response);
            } else if (data.error === 'NO_API_KEY') {
                this._addMsg('error', '⚙️ No API key. Click the gear icon to add your Gemini API key.');
            } else {
                this._addMsg('error', data.error || 'Something went wrong. Please try again.');
            }
        } catch {
            typingEl?.remove();
            this._addMsg('error', 'Request timed out or network error. Please try again.');
        } finally {
            this._setInputState(false);
        }
    }

    _buildBoneContext() {
        if (!this.currentBone) return '';
        const b = this.currentBone;
        return [
            b.scientific_name && `Scientific name: ${b.scientific_name}`,
            b.category        && `Category: ${b.category}`,
            b.system          && `System: ${b.system}`,
            b.function        && `Function: ${b.function}`,
            b.fact            && `Fact: ${b.fact}`,
        ].filter(Boolean).join('. ');
    }

    _addMsg(type, text) {
        const div = document.createElement('div');
        div.className = `chat-msg ${type}`;
        div.textContent = text;
        this.messages?.appendChild(div);
        this._scrollBottom();
        return div;
    }

    _addTyping() {
        const div = document.createElement('div');
        div.className = 'chat-typing';
        div.innerHTML = '<div class="chat-typing-dot"></div><div class="chat-typing-dot"></div><div class="chat-typing-dot"></div>';
        this.messages?.appendChild(div);
        this._scrollBottom();
        return div;
    }

    _scrollBottom() {
        if (this.messages) this.messages.scrollTop = this.messages.scrollHeight;
    }

    _setInputState(busy) {
        this.isBusy = busy;
        if (this.input)   this.input.disabled   = busy;
        if (this.sendBtn) this.sendBtn.disabled  = busy;
    }
}

/* ============================================================
   BONE SCANNER — polls API, updates the UI panels
   ============================================================ */
class BoneScanner {
    constructor(chat) {
        this.chat = chat;
        this.discoveredBones = new Map();
        this.currentBoneKey  = null;
        this.totalBones = 16;
        // Debounce touch-lost so one missed poll doesn't clear panel or reload 3D
        this._noTouchPollCount = 0;
        this._touchLostDebouncePolls = 4;  // require 4 consecutive no-touch polls (~600ms) before clearing
        // Avoid re-rendering discovered list when unchanged
        this._lastRenderedDiscoveredKeys = null;
        // Avoid reloading same 3D model
        this._lastLoadedBoneKey = null;

        this.els = {
            bonesFound:      document.getElementById('bones-found'),
            totalTouches:    document.getElementById('total-touches'),
            sessionTime:     document.getElementById('session-time'),
            detPose:         document.getElementById('det-pose'),
            detHand:         document.getElementById('det-hand'),
            detFace:         document.getElementById('det-face'),
            detTouch:        document.getElementById('det-touch'),
            ringFill:        document.getElementById('ring-fill'),
            ringNum:         document.getElementById('ring-num'),
            discList:        document.getElementById('discovered-list'),
            touchHud:        document.getElementById('touch-hud'),
            touchHudName:    document.getElementById('touch-hud-name'),
            videoLoading:    document.getElementById('video-loading'),
            videoFeed:       document.getElementById('video-feed'),
            bonePlaceholder: document.getElementById('bone-placeholder'),
            boneContent:     document.getElementById('bone-content'),
            boneCat:         document.getElementById('bone-category'),
            boneName:        document.getElementById('bone-name'),
            boneSci:         document.getElementById('bone-scientific'),
            boneSystem:      document.getElementById('bone-system'),
            boneFn:          document.getElementById('bone-function'),
            boneDetail:      document.getElementById('bone-detail'),
        };

        this._watchVideoLoad();
        this._startPolling();
    }

    /* ---- Video loading ---- */
    _watchVideoLoad() {
        const { videoFeed, videoLoading } = this.els;
        if (!videoFeed) return;
        const hide = () => videoLoading?.classList.add('hidden');
        videoFeed.addEventListener('load', hide);
        videoFeed.addEventListener('error', () => {
            if (videoLoading) videoLoading.querySelector('.loading-text').textContent = 'Camera Error';
        });
        setTimeout(hide, 4000);
    }

    /* ---- Polling ---- */
    _startPolling() {
        setInterval(() => this._fetchStats(),       600);
        setInterval(() => this._fetchTouchedBone(), 150);
        setInterval(() => this._fetchDiscovered(),  1500);
    }

    async _get(url) {
        try {
            const r = await fetch(url, { signal: AbortSignal.timeout(5000) });
            return r.ok ? r.json() : null;
        } catch { return null; }
    }

    /* ---- Stats ---- */
    async _fetchStats() {
        const d = await this._get('/api/stats');
        if (!d) return;
        if (this.els.bonesFound)   this.els.bonesFound.textContent   = d.unique_bones  || 0;
        if (this.els.totalTouches) this.els.totalTouches.textContent = d.total_touches || 0;
        const elapsed = Math.floor(Date.now() / 1000 - (d.session_start || 0));
        const m = Math.floor(elapsed / 60), s = elapsed % 60;
        if (this.els.sessionTime) {
            this.els.sessionTime.textContent = `${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;
        }
    }

    /* ---- Touched bone (sticky panel) ---- */
    async _fetchTouchedBone() {
        const bone = await this._get('/api/touched_bone');

        if (bone?.key) {
            this._noTouchPollCount = 0;
            if (bone.key !== this.currentBoneKey) {
                this.currentBoneKey = bone.key;
                this._showBone(bone);
                this.chat.setBone(bone);  // update chat context
            }
            this._hudShow(bone.name);
            this._setDet('detTouch', 'LOCKED', 'active');
            this._setDet('detPose',  'ACTIVE', 'active');
            this._setDet('detHand',  'ACTIVE', 'active');
        } else {
            // Debounce touch-lost: only clear after several consecutive no-touch polls
            this._noTouchPollCount += 1;
            if (this._noTouchPollCount >= this._touchLostDebouncePolls) {
                this.currentBoneKey = null;
                this._lastLoadedBoneKey = null;  // allow 3D to load again when bone is touched again
                this._hudHide();
                this._setDet('detTouch', 'STANDBY', 'ready');
            }
            // Keep showing last bone and HUD until debounce threshold
        }
    }

    _showBone(b) {
        const e = this.els;
        if (e.bonePlaceholder) e.bonePlaceholder.style.display = 'none';
        if (e.boneContent)     e.boneContent.classList.add('visible');
        if (e.boneCat)    e.boneCat.textContent    = b.category        || '';
        if (e.boneName)   e.boneName.textContent   = b.name            || '';
        if (e.boneSci)    e.boneSci.textContent    = b.scientific_name || '';
        if (e.boneSystem) e.boneSystem.textContent = b.system          || '—';
        if (e.boneFn)     e.boneFn.textContent     = b.function        || '—';
        if (e.boneDetail) e.boneDetail.textContent = b.detailed_info   || b.fact || '';
        // Load 3D model only when bone actually changed (avoids reload flicker)
        if (this.viewer && b.key !== this._lastLoadedBoneKey) {
            this._lastLoadedBoneKey = b.key;
            this.viewer.loadBone(b.name);
        }
    }

    _hudShow(name) {
        const { touchHud, touchHudName } = this.els;
        if (!touchHud) return;
        touchHudName.textContent = name;
        touchHud.classList.add('visible');
    }

    _hudHide() {
        this.els.touchHud?.classList.remove('visible');
    }

    _setDet(id, text, cls) {
        const el = this.els[id];
        if (!el) return;
        el.textContent = text;
        el.className   = `detection-val ${cls}`;
    }

    /* ---- Discovered bones ---- */
    async _fetchDiscovered() {
        const list = await this._get('/api/discovered');
        if (!list) return;

        const prev = this.discoveredBones.size;
        list.forEach(b => {
            if (!this.discoveredBones.has(b.key)) {
                this.discoveredBones.set(b.key, b);
                if (prev > 0) this._toast('🦴 New Bone!', b.name);
            }
        });

        const c = list.length;
        const { ringFill, ringNum } = this.els;
        if (ringFill) {
            const circ = 2 * Math.PI * 42;
            ringFill.style.strokeDashoffset = circ - (c / this.totalBones) * circ;
        }
        if (ringNum) ringNum.textContent = c;

        // Only re-render when the set of keys actually changed (avoids flicker)
        const keys = list.map(b => b.key).sort().join(',');
        if (keys === this._lastRenderedDiscoveredKeys) return;
        this._lastRenderedDiscoveredKeys = keys;
        this._renderDiscovered(list);
    }

    _renderDiscovered(list) {
        const c = this.els.discList;
        if (!c) return;
        if (!list.length) {
            c.innerHTML = `<div class="empty-disc"><div class="empty-disc-icon">🦴</div><p>No bones found yet.<br>Start scanning!</p></div>`;
            return;
        }
        const order = ['Head & Face', 'Upper Limb', 'Pelvic Girdle', 'Lower Limb'];
        const sorted = [...list].sort((a, b) => order.indexOf(a.category) - order.indexOf(b.category));
        const catShort = { 'Head & Face': 'Face', 'Upper Limb': 'Arm', 'Pelvic Girdle': 'Pelvis', 'Lower Limb': 'Leg' };
        c.innerHTML = sorted.map(b => `
            <div class="disc-chip">
                <span class="disc-chip-dot"></span>
                <span class="disc-chip-name">${b.name}</span>
                <span class="disc-chip-cat">${catShort[b.category] || b.category}</span>
            </div>`).join('');
    }

    _toast(title, sub) {
        const c = document.getElementById('toast-container');
        if (!c) return;
        const t = document.createElement('div');
        t.className = 'toast';
        t.innerHTML = `<span class="toast-icon">✨</span><div class="toast-body"><div class="toast-title">${title}</div><div class="toast-sub">${sub}</div></div>`;
        c.appendChild(t);
        setTimeout(() => t.remove(), 4200);
    }
}

/* ============================================================
   BOOT
   ============================================================ */
function bootScanner() {
    if (!document.querySelector('.scanner-page')) return;

    const viewer   = new BoneViewer3D();
    const settings = new SettingsModal();

    // Wire settings button
    document.getElementById('settings-btn')?.addEventListener('click', () => settings.open());

    const chat    = new ChatWidget(settings);
    const scanner = new BoneScanner(chat);
    scanner.viewer = viewer;  // give scanner access to the viewer
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bootScanner);
} else {
    bootScanner();
}
