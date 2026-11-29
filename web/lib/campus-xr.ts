import * as THREE from 'three';
import { XRControllerModelFactory } from 'three/addons/webxr/XRControllerModelFactory.js';
import type { WalkWorld } from './campus-walk';

export type VRLandmark = {
  id: string;
  name: string;
  position: [number, number, number];
  vrPad: [number, number, number];
  lookAt: [number, number, number];
  summary: string;
};

export const VR_LANDMARKS: VRLandmark[] = [
  {
    id: '27',
    name: '光华楼',
    position: [131.2, 35, -224.8],
    vrPad: [131.2, 0, -138],
    lookAt: [131.2, 36, -224.8],
    summary: '复旦主地标双塔（v9 精修：6 节点 / 43 DC / 89,132 面 / 高度 99.6 m）',
  },
  {
    id: '29',
    name: '相辉堂',
    position: [-308.8, 6, -178],
    vrPad: [-289, 0, -155],
    lookAt: [-308.8, 6.5, -178],
    summary: '历史南堂与 2017 北扩剧场（v31 精修：1 节点 / 14 DC / 24,700 面）',
  },
  {
    id: '43',
    name: '子彬院',
    position: [-255.2, 7, -142],
    vrPad: [-255.2, 0, -108],
    lookAt: [-255.2, 7, -142],
    summary: '历史文保合院建筑（v17 精修：1 节点 / 11 DC / 44,680 面）',
  },
  {
    id: '65',
    name: '复旦校门',
    position: [-40, 4, -6.4],
    vrPad: [-40, 0, 14],
    lookAt: [-40, 4, -6.4],
    summary: '邯郸路正南校门广场（坐标原点基准，正南指向 +Z）',
  },
  {
    id: '58',
    name: '毛主席像',
    position: [-40, 4.5, -66.4],
    vrPad: [-35, 0, -51],
    lookAt: [-40, 4.5, -66.4],
    summary: '中轴广场纪念雕像（1:1 米制尺度基准点）',
  },
  {
    id: '17',
    name: '第四教学楼',
    position: [-154.4, 9, -204],
    vrPad: [-176, 0, -166],
    lookAt: [-154.4, 9, -204],
    summary: '六层灰白教学楼与门前叠书雕塑（实景照片重建）',
  },
];

export type XRMode = 'off' | 'native' | 'stereo' | 'mono';

export type XRTelemetry = {
  mode: XRMode;
  nativeSupported: boolean;
  teleportValid: boolean;
  teleportDistance: number | null;
  gazeProgress: number; // 0..1
  gazeTargetLabel: string;
  activeLandmark: VRLandmark | null;
  eyeHeight: number;
  rigPosition: [number, number, number];
};

const ARC_SAMPLES = 28;
const EYE_HEIGHT = 1.68;
const GRAVITY = 9.8;
const TELEPORT_SPEED = 9.6;
const GAZE_LANDMARK_DWELL = 1.15;
const GAZE_GROUND_DWELL = 1.4;

/**
 * WebXR + Desktop Stereoscopic VR Controller for FudanCampus.
 *
 * Provides:
 * 1. Standards-compliant WebXR ('immersive-vr') head tracking & 6DoF player rig.
 * 2. Dual-controller laser pointers + collision-validated parabolic teleportation.
 * 3. Controller thumbstick locomotion + 30-degree comfort snap-turning.
 * 4. Head-tracked gaze reticle with dwell trigger (landmark inspection + ground teleport).
 * 5. Desktop StereoCamera (IPD 64 mm) simulation mode for headset-free testing & review.
 */
export class CampusXRController {
  readonly rig = new THREE.Group();
  readonly stereoCamera = new THREE.StereoCamera();

  private mode: XRMode = 'off';
  private nativeSupported = false;
  private xrSession: XRSession | null = null;
  private prevCameraParent: THREE.Object3D | null = null;
  private world: WalkWorld | undefined;

  private controllers: THREE.XRTargetRaySpace[] = [];
  private grips: THREE.XRGripSpace[] = [];
  private activeTeleportController: THREE.Object3D | null = null;
  private simAimingTeleport = false;

  private arcPositions = new Float32Array(ARC_SAMPLES * 3);
  private arcGeometry = new THREE.BufferGeometry();
  private arcMaterial = new THREE.LineBasicMaterial({
    color: 0x34d399,
    transparent: true,
    opacity: 0.92,
  });
  private arcLine: THREE.Line;

  private markerGroup = new THREE.Group();
  private markerRing: THREE.Mesh;
  private markerCore: THREE.Mesh;
  private markerMatValid = new THREE.MeshBasicMaterial({
    color: 0x22c55e,
    transparent: true,
    opacity: 0.88,
    side: THREE.DoubleSide,
    depthWrite: false,
  });
  private markerMatInvalid = new THREE.MeshBasicMaterial({
    color: 0xef4444,
    transparent: true,
    opacity: 0.85,
    side: THREE.DoubleSide,
    depthWrite: false,
  });

  private beaconGroup = new THREE.Group();
  private beaconMeshes: { landmark: VRLandmark; mesh: THREE.Mesh; ring: THREE.Mesh }[] = [];

  private teleportPoint = new THREE.Vector3();
  private teleportValid = false;
  private teleportDistance: number | null = null;

  private gazeTimer = 0;
  private gazeTargetKey = '';
  private gazeTargetLabel = '';
  private gazeGroundPoint = new THREE.Vector3();
  private gazeGroundValid = false;
  private activeLandmark: VRLandmark | null = null;
  private snapCooldown = 0;

  private simYaw = 0;
  private simPitch = 0;

  private tmpOrigin = new THREE.Vector3();
  private tmpDir = new THREE.Vector3();
  private tmpQuat = new THREE.Quaternion();
  private tmpForward = new THREE.Vector3();
  private tmpRight = new THREE.Vector3();
  private tmpPoint = new THREE.Vector3();
  private tmpVel = new THREE.Vector3();
  private tmpTo = new THREE.Vector3();

  private scene: THREE.Scene;
  private camera: THREE.PerspectiveCamera;
  private renderer: THREE.WebGLRenderer;
  private onStateChange: (state: XRTelemetry) => void;

  constructor(
    scene: THREE.Scene,
    camera: THREE.PerspectiveCamera,
    renderer: THREE.WebGLRenderer,
    onStateChange: (state: XRTelemetry) => void,
  ) {
    this.scene = scene;
    this.camera = camera;
    this.renderer = renderer;
    this.onStateChange = onStateChange;

    this.rig.name = 'VRPlayerRig';
    this.stereoCamera.eyeSep = 0.064; // Standard 64 mm interpupillary distance

    this.renderer.xr.enabled = true;
    this.renderer.xr.setReferenceSpaceType('local-floor');

    // Parabolic teleport arc mesh
    this.arcGeometry.setAttribute('position', new THREE.BufferAttribute(this.arcPositions, 3));
    this.arcLine = new THREE.Line(this.arcGeometry, this.arcMaterial);
    this.arcLine.frustumCulled = false;
    this.arcLine.visible = false;
    this.scene.add(this.arcLine);

    // Ground teleport landing indicator
    this.markerRing = new THREE.Mesh(
      new THREE.RingGeometry(0.42, 0.62, 32),
      this.markerMatValid,
    );
    this.markerRing.rotation.x = -Math.PI / 2;
    this.markerCore = new THREE.Mesh(
      new THREE.CircleGeometry(0.18, 24),
      this.markerMatValid,
    );
    this.markerCore.rotation.x = -Math.PI / 2;
    this.markerGroup.add(this.markerRing, this.markerCore);
    this.markerGroup.visible = false;
    this.scene.add(this.markerGroup);

    // Subtle floating VR landmark gaze beacons (visible only during VR mode)
    this.beaconGroup.name = 'VRLandmarkBeacons';
    this.beaconGroup.visible = false;
    for (const lm of VR_LANDMARKS) {
      const orb = new THREE.Mesh(
        new THREE.OctahedronGeometry(0.65, 0),
        new THREE.MeshBasicMaterial({
          color: 0xd4a34a,
          transparent: true,
          opacity: 0.82,
          wireframe: true,
        }),
      );
      orb.position.set(lm.vrPad[0], lm.vrPad[1] + 2.6, lm.vrPad[2]);
      const ring = new THREE.Mesh(
        new THREE.RingGeometry(0.9, 1.15, 28),
        new THREE.MeshBasicMaterial({
          color: 0x34d399,
          transparent: true,
          opacity: 0.65,
          side: THREE.DoubleSide,
        }),
      );
      ring.rotation.x = -Math.PI / 2;
      ring.position.set(lm.vrPad[0], lm.vrPad[1] + 0.08, lm.vrPad[2]);
      this.beaconGroup.add(orb, ring);
      this.beaconMeshes.push({ landmark: lm, mesh: orb, ring });
    }
    this.scene.add(this.beaconGroup);

    this.setupXRControllers();
    void this.probeNativeXR();
  }

  private async probeNativeXR() {
    try {
      if (typeof navigator !== 'undefined' && navigator.xr) {
        this.nativeSupported = await navigator.xr.isSessionSupported('immersive-vr');
        this.emit();
      }
    } catch {
      this.nativeSupported = false;
    }
  }

  private setupXRControllers() {
    const factory = new XRControllerModelFactory();
    const rayGeo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(0, 0, -14),
    ]);
    const rayMat = new THREE.LineBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.72,
    });

    for (let i = 0; i < 2; i++) {
      const controller = this.renderer.xr.getController(i);
      const laser = new THREE.Line(rayGeo, rayMat);
      laser.name = `xr-ray-${i}`;
      controller.add(laser);

      controller.addEventListener('selectstart', () => {
        this.activeTeleportController = controller;
      });
      controller.addEventListener('selectend', () => {
        if (this.activeTeleportController === controller) {
          if (this.teleportValid) this.commitTeleport(this.teleportPoint);
          this.activeTeleportController = null;
          this.arcLine.visible = false;
          this.markerGroup.visible = false;
        }
      });

      const grip = this.renderer.xr.getControllerGrip(i);
      grip.add(factory.createControllerModel(grip));

      this.rig.add(controller, grip);
      this.controllers.push(controller);
      this.grips.push(grip);
    }
  }

  setWalkWorld(world: WalkWorld | undefined) {
    this.world = world;
  }

  getMode(): XRMode {
    return this.mode;
  }

  isActive(): boolean {
    return this.mode !== 'off';
  }

  isNativePresenting(): boolean {
    return this.mode === 'native' && this.renderer.xr.isPresenting;
  }

  isStereoSim(): boolean {
    return this.mode === 'stereo';
  }

  isNativeSupported(): boolean {
    return this.nativeSupported;
  }

  setSimTeleportAim(active: boolean) {
    if (this.mode !== 'stereo' && this.mode !== 'mono') return;
    if (this.simAimingTeleport && !active && this.teleportValid) {
      this.commitTeleport(this.teleportPoint);
    }
    this.simAimingTeleport = active;
    if (!active) {
      this.arcLine.visible = false;
      this.markerGroup.visible = false;
    }
  }

  adjustSimLook(deltaYaw: number, deltaPitch: number) {
    if (this.mode !== 'stereo' && this.mode !== 'mono') return;
    this.simYaw -= deltaYaw;
    this.simPitch = THREE.MathUtils.clamp(this.simPitch - deltaPitch, -1.15, 1.15);
    this.camera.rotation.set(this.simPitch, this.simYaw, 0, 'YXZ');
  }

  setSimDisplayMode(next: 'stereo' | 'mono') {
    if (this.mode === 'stereo' || this.mode === 'mono') {
      this.mode = next;
      this.emit();
    }
  }

  jumpToLandmark(landmarkId: string) {
    const lm = VR_LANDMARKS.find((l) => l.id === landmarkId);
    if (!lm) return;
    const target = this.resolveGround(lm.vrPad[0], lm.vrPad[2], lm.vrPad[1]);
    this.rig.position.copy(target);
    this.activeLandmark = lm;
    if (this.mode === 'stereo' || this.mode === 'mono') {
      this.lookSimAt(lm.lookAt);
    }
    this.emit();
  }

  private lookSimAt(target: [number, number, number]) {
    const eye = new THREE.Vector3(
      this.rig.position.x,
      this.rig.position.y + EYE_HEIGHT,
      this.rig.position.z,
    );
    const dx = target[0] - eye.x;
    const dy = target[1] - eye.y;
    const dz = target[2] - eye.z;
    const horiz = Math.hypot(dx, dz) || 1;
    this.simYaw = Math.atan2(-dx, -dz);
    this.simPitch = THREE.MathUtils.clamp(Math.atan2(dy, horiz), -1.1, 1.1);
    this.camera.rotation.set(this.simPitch, this.simYaw, 0, 'YXZ');
  }

  private resolveGround(x: number, z: number, fallbackY = 0): THREE.Vector3 {
    if (this.world) {
      try {
        const safe = this.world.spawn(new THREE.Vector3(x, fallbackY, z));
        return new THREE.Vector3(safe.start.x, safe.start.y - 0.31, safe.start.z);
      } catch {
        const y = this.world.floor(x, z, 6);
        if (Number.isFinite(y)) return new THREE.Vector3(x, y, z);
      }
    }
    return new THREE.Vector3(x, fallbackY, z);
  }

  async enterVR(
    preferredStart: THREE.Vector3,
    lookTarget: THREE.Vector3,
    forceMode?: 'stereo' | 'mono',
  ): Promise<XRMode> {
    const ground = this.resolveGround(preferredStart.x, preferredStart.z, 0);
    this.rig.position.copy(ground);
    if (!this.rig.parent) this.scene.add(this.rig);

    this.beaconGroup.visible = true;
    this.activeLandmark = this.nearestLandmark(ground);

    if (!forceMode && this.nativeSupported && navigator.xr) {
      try {
        const session = await navigator.xr.requestSession('immersive-vr', {
          optionalFeatures: ['local-floor', 'bounded-floor', 'hand-tracking'],
        });
        this.xrSession = session;
        if (this.camera.parent !== this.rig) this.prevCameraParent = this.camera.parent;
        this.rig.add(this.camera);
        this.camera.position.set(0, 0, 0);
        this.camera.rotation.set(0, 0, 0);
        this.camera.near = 0.08;
        this.camera.updateProjectionMatrix();
        await this.renderer.xr.setSession(session);
        this.mode = 'native';
        session.addEventListener('end', () => {
          this.xrSession = null;
          this.cleanupExit();
        });
        this.emit();
        return 'native';
      } catch (err) {
        console.warn('Native WebXR unavailable; switching to Stereo HMD Simulation', err);
      }
    }

    // Desktop Stereoscopic / HMD Simulation Mode
    if (this.camera.parent !== this.rig) this.prevCameraParent = this.camera.parent;
    this.rig.add(this.camera);
    this.camera.position.set(0, EYE_HEIGHT, 0);
    this.camera.near = 0.08;
    this.camera.fov = 72;
    this.camera.updateProjectionMatrix();
    this.lookSimAt([lookTarget.x, Math.max(2.2, lookTarget.y), lookTarget.z]);
    this.mode = forceMode ?? 'stereo';
    this.emit();
    return this.mode;
  }

  async exitVR() {
    if (this.xrSession) {
      try {
        await this.xrSession.end();
      } catch {
        this.cleanupExit();
      }
      return;
    }
    this.cleanupExit();
  }

  private cleanupExit() {
    if (this.camera.parent === this.rig) {
      const worldPos = this.camera.getWorldPosition(new THREE.Vector3());
      const worldQuat = this.camera.getWorldQuaternion(new THREE.Quaternion());
      const restoreParent = this.prevCameraParent ?? this.scene;
      restoreParent.add(this.camera);
      this.camera.position.copy(worldPos);
      this.camera.quaternion.copy(worldQuat);
    }
    this.prevCameraParent = null;
    this.camera.near = 1;
    this.camera.fov = 43;
    this.camera.updateProjectionMatrix();
    this.mode = 'off';
    this.activeTeleportController = null;
    this.simAimingTeleport = false;
    this.arcLine.visible = false;
    this.markerGroup.visible = false;
    this.beaconGroup.visible = false;
    this.gazeTimer = 0;
    this.gazeTargetKey = '';
    this.gazeTargetLabel = '';
    this.emit();
  }

  private nearestLandmark(p: THREE.Vector3): VRLandmark | null {
    let best: VRLandmark | null = null;
    let bestD = 90;
    for (const lm of VR_LANDMARKS) {
      const d = Math.hypot(p.x - lm.vrPad[0], p.z - lm.vrPad[2]);
      if (d < bestD) {
        bestD = d;
        best = lm;
      }
    }
    return best;
  }

  private commitTeleport(target: THREE.Vector3) {
    this.rig.position.set(target.x, target.y, target.z);
    this.activeLandmark = this.nearestLandmark(target) ?? this.activeLandmark;
    this.gazeTimer = 0;
    this.emit();
  }

  private evaluateParabola(origin: THREE.Vector3, dir: THREE.Vector3) {
    this.tmpVel.copy(dir).normalize().multiplyScalar(TELEPORT_SPEED);
    let hitFound = false;
    let valid = false;
    let lastValidPos = this.tmpPoint.copy(origin);
    const dtStep = 0.085;

    for (let i = 0; i < ARC_SAMPLES; i++) {
      const t = i * dtStep;
      const x = origin.x + this.tmpVel.x * t;
      const y = origin.y + this.tmpVel.y * t - 0.5 * GRAVITY * t * t;
      const z = origin.z + this.tmpVel.z * t;

      if (!hitFound && i > 1) {
        const floorY = this.world ? this.world.floor(x, z, Math.max(y + 1.2, 2.8)) : 0;
        if (Number.isFinite(floorY) && y <= floorY + 0.08 && floorY >= -0.6 && floorY <= 2.4) {
          hitFound = true;
          const blocked = this.world ? this.world.blocked(x, z) : false;
          const dist = Math.hypot(x - origin.x, z - origin.z);
          valid = !blocked && dist >= 1.5 && dist <= 38;
          this.teleportPoint.set(x, floorY, z);
          this.teleportDistance = dist;
          lastValidPos = this.teleportPoint;
        }
      }

      const px = hitFound ? lastValidPos.x : x;
      const py = hitFound ? lastValidPos.y + 0.05 : Math.max(-0.5, y);
      const pz = hitFound ? lastValidPos.z : z;
      this.arcPositions[i * 3] = px;
      this.arcPositions[i * 3 + 1] = py;
      this.arcPositions[i * 3 + 2] = pz;
    }

    this.arcGeometry.attributes.position.needsUpdate = true;
    this.teleportValid = hitFound && valid;
    this.arcMaterial.color.setHex(this.teleportValid ? 0x34d399 : 0xef4444);
    this.arcLine.visible = true;

    if (hitFound) {
      this.markerGroup.position.set(
        this.teleportPoint.x,
        this.teleportPoint.y + 0.06,
        this.teleportPoint.z,
      );
      this.markerRing.material = this.teleportValid ? this.markerMatValid : this.markerMatInvalid;
      this.markerCore.material = this.teleportValid ? this.markerMatValid : this.markerMatInvalid;
      this.markerGroup.visible = true;
    } else {
      this.markerGroup.visible = false;
      this.teleportDistance = null;
    }
    this.emit();
  }

  private moveRigHorizontal(dx: number, dz: number) {
    const nx = this.rig.position.x + dx;
    const nz = this.rig.position.z + dz;
    if (Math.abs(nx) > 1400 || Math.abs(nz) > 1100) return;

    if (!this.world) {
      this.rig.position.x = nx;
      this.rig.position.z = nz;
      return;
    }

    let cx = this.rig.position.x;
    let cz = this.rig.position.z;
    if (!this.world.blocked(nx, cz)) cx = nx;
    if (!this.world.blocked(cx, nz)) cz = nz;
    const fy = this.world.floor(cx, cz, this.rig.position.y + 2.2);
    if (Number.isFinite(fy) && fy >= -0.6 && fy <= 3.0) {
      this.rig.position.set(cx, fy, cz);
    }
  }

  update(dt: number, simKeys?: Set<string>) {
    if (this.mode === 'off') return;
    const clampedDt = Math.min(0.05, Math.max(0.001, dt));

    // Animate landmark gaze beacons gently (hide the beacon of the pad user is currently standing on)
    const tNow = performance.now() * 0.001;
    for (const b of this.beaconMeshes) {
      const distPad = Math.hypot(
        this.rig.position.x - b.landmark.vrPad[0],
        this.rig.position.z - b.landmark.vrPad[2],
      );
      const showBeacon = distPad > 6.5;
      b.mesh.visible = showBeacon;
      b.ring.visible = showBeacon;
      if (!showBeacon) continue;
      b.mesh.rotation.y = tNow * 0.85;
      b.mesh.position.y = b.landmark.vrPad[1] + 2.6 + Math.sin(tNow * 2.1) * 0.14;
    }

    // 1. Native WebXR gamepad locomotion + comfort snap turn
    if (this.mode === 'native' && this.xrSession) {
      this.snapCooldown = Math.max(0, this.snapCooldown - clampedDt);
      for (const source of this.xrSession.inputSources) {
        const gp = source.gamepad;
        if (!gp || gp.axes.length < 4) continue;
        const ax = gp.axes[2] ?? 0;
        const ay = gp.axes[3] ?? 0;
        if (source.handedness === 'left' && (Math.abs(ax) > 0.16 || Math.abs(ay) > 0.16)) {
          this.camera.getWorldDirection(this.tmpForward);
          this.tmpForward.y = 0;
          if (this.tmpForward.lengthSq() > 1e-4) this.tmpForward.normalize();
          this.tmpRight.set(-this.tmpForward.z, 0, this.tmpForward.x);
          const speed = 3.2 * clampedDt;
          this.moveRigHorizontal(
            (this.tmpRight.x * ax - this.tmpForward.x * ay) * speed,
            (this.tmpRight.z * ax - this.tmpForward.z * ay) * speed,
          );
        } else if (source.handedness === 'right' && Math.abs(ax) > 0.72 && this.snapCooldown <= 0) {
          this.rig.rotation.y -= Math.sign(ax) * (Math.PI / 6);
          this.snapCooldown = 0.34;
        }
      }
    }

    // 2. Desktop VR simulation WASD locomotion
    if ((this.mode === 'stereo' || this.mode === 'mono') && simKeys && simKeys.size > 0) {
      const fwd =
        Number(simKeys.has('KeyW') || simKeys.has('ArrowUp')) -
        Number(simKeys.has('KeyS') || simKeys.has('ArrowDown'));
      const side =
        Number(simKeys.has('KeyD') || simKeys.has('ArrowRight')) -
        Number(simKeys.has('KeyA') || simKeys.has('ArrowLeft'));
      if (fwd !== 0 || side !== 0) {
        const speed = (simKeys.has('ShiftLeft') || simKeys.has('ShiftRight') ? 5.2 : 2.8) * clampedDt;
        const move = new THREE.Vector3(side, 0, -fwd)
          .normalize()
          .applyAxisAngle(new THREE.Vector3(0, 1, 0), this.simYaw)
          .multiplyScalar(speed);
        this.moveRigHorizontal(move.x, move.z);
      }
    }

    // 3. Parabolic teleport ray evaluation (XR controller or Desktop aim mode)
    if (this.activeTeleportController) {
      this.activeTeleportController.getWorldPosition(this.tmpOrigin);
      this.activeTeleportController.getWorldQuaternion(this.tmpQuat);
      this.tmpDir.set(0, 0, -1).applyQuaternion(this.tmpQuat).normalize();
      this.evaluateParabola(this.tmpOrigin, this.tmpDir);
    } else if (this.simAimingTeleport) {
      this.camera.getWorldPosition(this.tmpOrigin);
      this.tmpOrigin.y -= 0.25;
      this.camera.getWorldDirection(this.tmpDir);
      // Keep parabolic aim comfortably pointed toward foreground walkable ground even when looking up at tall towers.
      this.tmpDir.y = Math.max(-0.55, Math.min(0.16, this.tmpDir.y));
      this.evaluateParabola(this.tmpOrigin, this.tmpDir);
    } else {
      this.updateGazeTrigger(clampedDt);
    }
  }

  private updateGazeTrigger(dt: number) {
    this.camera.getWorldPosition(this.tmpOrigin);
    this.camera.getWorldDirection(this.tmpDir);

    // Check landmark gaze beacons first
    let matchedLandmark: VRLandmark | null = null;
    let bestCos = Math.cos(THREE.MathUtils.degToRad(9.5));
    for (const lm of VR_LANDMARKS) {
      this.tmpTo.set(
        lm.vrPad[0] - this.tmpOrigin.x,
        lm.vrPad[1] + 2.6 - this.tmpOrigin.y,
        lm.vrPad[2] - this.tmpOrigin.z,
      );
      const dist = this.tmpTo.length();
      if (dist < 4 || dist > 150) continue;
      const cos = this.tmpTo.divideScalar(dist).dot(this.tmpDir);
      if (cos > bestCos) {
        bestCos = cos;
        matchedLandmark = lm;
      }
    }

    if (matchedLandmark) {
      const key = `lm:${matchedLandmark.id}`;
      if (this.gazeTargetKey !== key) {
        this.gazeTargetKey = key;
        this.gazeTimer = 0;
      }
      this.gazeTimer += dt;
      this.gazeTargetLabel = `凝视地标 · ${matchedLandmark.id} ${matchedLandmark.name}`;
      this.markerGroup.visible = false;
      if (this.gazeTimer >= GAZE_LANDMARK_DWELL) {
        this.activeLandmark = matchedLandmark;
        this.jumpToLandmark(matchedLandmark.id);
        this.gazeTimer = 0;
        this.gazeTargetKey = '';
      }
      this.emit();
      return;
    }

    // Check downward ground gaze teleport (pitch below -16 deg)
    if (this.tmpDir.y < -0.26) {
      const t = (this.rig.position.y - this.tmpOrigin.y) / this.tmpDir.y;
      if (t > 3.2 && t < 20) {
        const gx = this.tmpOrigin.x + this.tmpDir.x * t;
        const gz = this.tmpOrigin.z + this.tmpDir.z * t;
        const fy = this.world ? this.world.floor(gx, gz, this.rig.position.y + 2.2) : 0;
        const blocked = this.world ? this.world.blocked(gx, gz) : false;
        this.gazeGroundValid = Number.isFinite(fy) && !blocked && fy >= -0.6 && fy <= 2.4;
        if (this.gazeGroundValid) {
          this.gazeGroundPoint.set(gx, fy, gz);
          this.markerGroup.position.set(gx, fy + 0.06, gz);
          this.markerRing.material = this.markerMatValid;
          this.markerCore.material = this.markerMatValid;
          this.markerGroup.visible = true;
          if (this.gazeTargetKey !== 'ground') {
            this.gazeTargetKey = 'ground';
            this.gazeTimer = 0;
          }
          this.gazeTimer += dt;
          this.gazeTargetLabel = `凝视瞬移 · ${t.toFixed(1)} m`;
          if (this.gazeTimer >= GAZE_GROUND_DWELL) {
            this.commitTeleport(this.gazeGroundPoint);
            this.gazeTimer = 0;
            this.gazeTargetKey = '';
            this.markerGroup.visible = false;
          }
          this.emit();
          return;
        }
      }
    }

    // No gaze target hit
    if (this.gazeTimer > 0 || this.gazeTargetKey !== '') {
      this.gazeTimer = 0;
      this.gazeTargetKey = '';
      this.gazeTargetLabel = '';
      this.markerGroup.visible = false;
      this.emit();
    }
  }

  /** Renders side-by-side dual-eye stereoscopic frame for Desktop VR Simulation mode. */
  renderStereo(width: number, height: number): { calls: number; triangles: number } {
    this.camera.updateMatrixWorld();
    this.stereoCamera.aspect = 0.5;
    this.stereoCamera.update(this.camera);

    const halfW = Math.floor(width / 2);
    const prevScissor = this.renderer.getScissorTest();
    this.renderer.setScissorTest(true);

    // Left eye
    this.renderer.setScissor(0, 0, halfW, height);
    this.renderer.setViewport(0, 0, halfW, height);
    this.renderer.render(this.scene, this.stereoCamera.cameraL);
    const leftCalls = this.renderer.info.render.calls;
    const leftTris = this.renderer.info.render.triangles;

    // Right eye
    this.renderer.setScissor(halfW, 0, width - halfW, height);
    this.renderer.setViewport(halfW, 0, width - halfW, height);
    this.renderer.render(this.scene, this.stereoCamera.cameraR);
    const totalCalls = leftCalls + this.renderer.info.render.calls;
    const totalTris = leftTris + this.renderer.info.render.triangles;

    this.renderer.setScissorTest(prevScissor);
    this.renderer.setViewport(0, 0, width, height);
    return { calls: totalCalls, triangles: totalTris };
  }

  getTelemetry(): XRTelemetry {
    const dwellDenom = this.gazeTargetKey.startsWith('lm:')
      ? GAZE_LANDMARK_DWELL
      : GAZE_GROUND_DWELL;
    return {
      mode: this.mode,
      nativeSupported: this.nativeSupported,
      teleportValid: this.teleportValid,
      teleportDistance: this.teleportDistance,
      gazeProgress: Math.min(1, this.gazeTimer / dwellDenom),
      gazeTargetLabel: this.gazeTargetLabel,
      activeLandmark: this.activeLandmark,
      eyeHeight: EYE_HEIGHT,
      rigPosition: [
        Number(this.rig.position.x.toFixed(2)),
        Number(this.rig.position.y.toFixed(2)),
        Number(this.rig.position.z.toFixed(2)),
      ],
    };
  }

  private lastEmit = 0;
  private emit(force = false) {
    const now = performance.now();
    if (!force && now - this.lastEmit < 60 && this.gazeTimer > 0) return;
    this.lastEmit = now;
    this.onStateChange(this.getTelemetry());
  }

  dispose() {
    if (this.xrSession) {
      void this.xrSession.end().catch(() => {});
      this.xrSession = null;
    }
    this.cleanupExit();
    this.scene.remove(this.rig, this.arcLine, this.markerGroup, this.beaconGroup);
    this.arcGeometry.dispose();
    this.arcMaterial.dispose();
    this.markerRing.geometry.dispose();
    this.markerCore.geometry.dispose();
    this.markerMatValid.dispose();
    this.markerMatInvalid.dispose();
    for (const b of this.beaconMeshes) {
      b.mesh.geometry.dispose();
      (b.mesh.material as THREE.Material).dispose();
      b.ring.geometry.dispose();
      (b.ring.material as THREE.Material).dispose();
    }
  }
}
