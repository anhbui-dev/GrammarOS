// Short synthesised tones, so there are no audio files to load. Muted per device in Cài đặt.
const NOTES = {
  ok: [[784, 0, 0.14], [1175, 0.09, 0.32]],
  no: [[294, 0, 0.16], [220, 0.11, 0.26]],
} as const;
let ctx: AudioContext | undefined;

export const soundOn = () => typeof localStorage !== "undefined" && localStorage.getItem("sound") !== "off";
export const setSound = (on: boolean) => localStorage.setItem("sound", on ? "on" : "off");

export function play(name: keyof typeof NOTES) {
  if (!soundOn() || typeof AudioContext === "undefined") return;
  ctx ??= new AudioContext();
  void ctx.resume(); // browsers start it suspended until a user gesture
  for (const [freq, at, len] of NOTES[name]) {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    const t = ctx.currentTime + at;
    osc.frequency.value = freq;
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(0.16, t + 0.012);
    gain.gain.exponentialRampToValueAtTime(0.001, t + len);
    osc.connect(gain).connect(ctx.destination);
    osc.start(t);
    osc.stop(t + len);
  }
}
