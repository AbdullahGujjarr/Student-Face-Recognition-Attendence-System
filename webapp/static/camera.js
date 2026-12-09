// Browser camera helper shared by the "Take photos" and "Take attendance" pages.
class Camera {
  constructor(box) {
    this.box = box;
    this.video = box.querySelector("video");
    this.msg = box.querySelector(".cam-msg");
    this.facing = "user";            // front camera first; "environment" = back camera
    this.stream = null;
    this.canvas = document.createElement("canvas");
  }

  get running() { return !!this.stream; }
  get mirrored() { return this.facing === "user"; }

  async start() {
    this.stop();
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      throw new Error("This browser cannot open the camera. Use a recent Chrome, Safari, Edge or Firefox over https.");
    }
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: this.facing, width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false,
      });
    } catch (err) {
      this.stream = null;
      if (err.name === "NotAllowedError") throw new Error("Camera permission was blocked. Allow the camera for this site in your browser settings, then reload.");
      if (err.name === "NotFoundError" || err.name === "OverconstrainedError") throw new Error("No camera was found on this device.");
      if (err.name === "NotReadableError") throw new Error("The camera is being used by another app. Close it and try again.");
      throw new Error("The camera could not be started: " + err.message);
    }
    this.video.muted = true;
    this.video.setAttribute("playsinline", "");
    this.video.srcObject = this.stream;
    await this.video.play();
    await new Promise(r => this.video.videoWidth ? r() : this.video.addEventListener("loadedmetadata", r, { once: true }));
    this.box.classList.toggle("mirror", this.mirrored);
    if (this.msg) this.msg.hidden = true;
  }

  stop() {
    if (this.stream) this.stream.getTracks().forEach(t => t.stop());
    this.stream = null;
    this.video.srcObject = null;
    if (this.msg) this.msg.hidden = false;
  }

  async flip() {
    this.facing = this.facing === "user" ? "environment" : "user";
    if (this.stream) await this.start();
  }

  // Current frame as a JPEG Blob, longest side at most maxSide pixels
  snapshot(maxSide = 640, quality = 0.8) {
    const vw = this.video.videoWidth, vh = this.video.videoHeight;
    if (!vw || !vh) return Promise.resolve(null);
    const scale = Math.min(1, maxSide / Math.max(vw, vh));
    this.canvas.width = Math.round(vw * scale);
    this.canvas.height = Math.round(vh * scale);
    this.canvas.getContext("2d").drawImage(this.video, 0, 0, this.canvas.width, this.canvas.height);
    return new Promise(r => this.canvas.toBlob(r, "image/jpeg", quality));
  }
}

const sleep = ms => new Promise(r => setTimeout(r, ms));

// Stop the camera when the page is hidden or closed (frees it on phones)
function stopCameraOnLeave(cam, onStop) {
  document.addEventListener("visibilitychange", () => { if (document.hidden && cam.running) { cam.stop(); onStop && onStop(); } });
  window.addEventListener("pagehide", () => cam.stop());
}
