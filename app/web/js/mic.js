// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
/* Passes the sound of the microphone to the page in pieces of a tenth of a second (an AudioWorklet, so it never stutters). */
registerProcessor('pcm', class extends AudioWorkletProcessor {
  constructor() {
    super();
    this.a = new Int16Array(sampleRate / 10);
    this.n = 0;
  }
  process([[c]]) {
    if (c) for (const x of c) {
      this.a[this.n++] = Math.max(-1, Math.min(1, x)) * 32767;
      if (this.n === this.a.length) {
        this.port.postMessage(this.a.slice());
        this.n = 0;
      }
    }
    return true;
  }
});
