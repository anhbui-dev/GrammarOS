// Hand-drawn stickers (PRD 28.5): one outline, one set of face parts. Static strings, no user data.
const O = 'stroke="#171b2e" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"';
const line = (d: string, w = 3) => `<path d="${d}" fill="none" stroke="#171b2e" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
const shape = (d: string, fill: string) => `<path d="${d}" fill="${fill}" ${O}/>`;
const dot = (x: number, y: number, r: number, fill: string) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" ${O}/>`;
const spark = (x: number, y: number, s = 1, c = "#ffd23f") => `<path transform="translate(${x} ${y}) scale(${s})" d="M0-10C2-3 3-2 10 0C3 2 2 3 0 10C-2 3-3 2-10 0C-3-2-2-3 0-10Z" fill="${c}" stroke="#171b2e" stroke-width="${2.2 / s}" stroke-linejoin="round"/>`;
const word = (x: number, y: number, size: number, text: string, fill: string) => `<text x="${x}" y="${y}" font-family="Bricolage Grotesque,sans-serif" font-weight="800" font-size="${size}" fill="${fill}" stroke="#171b2e" stroke-width="2.5" paint-order="stroke">${text}</text>`;
const heart = (x: number, y: number, s = 1) => `<path transform="translate(${x} ${y}) scale(${s})" d="M0 9C-16-2-9-13 0-5C9-13 16-2 0 9Z" fill="#ff5d73" stroke="#171b2e" stroke-width="${2.6 / s}" stroke-linejoin="round"/>`;

const CAPY = {
  hand: "#bd8454", ey: 54, el: 41, er: 79, my: 87, cy: 68,
  body: dot(28, 41, 7, "#a96f41") + dot(92, 41, 7, "#a96f41")
    + shape("M27 46Q28 31 44 31H76Q92 31 93 46L99 88C99 103 84 108 60 108S21 103 21 88Z", "#c9915c")
    + `<rect x="36" y="64" width="48" height="36" rx="19" fill="#a96f41" ${O}/>`
    + dot(60, 23, 12, "#ff9a1f") + shape("M62 12q10-10 19-3q-8 10-19 3Z", "#4cc38a"),
  over: () => `<ellipse cx="51" cy="75" rx="3" ry="4" fill="#171b2e"/><ellipse cx="69" cy="75" rx="3" ry="4" fill="#171b2e"/>`,
};

function poses(c: typeof CAPY) {
  const { ey, el, er, my, cy } = c;
  const open = (y: number = ey) => [el, er].map(x => `<ellipse cx="${x}" cy="${y}" rx="4.2" ry="5.6" fill="#171b2e"/><circle cx="${x + 1.4}" cy="${y - 2}" r="1.6" fill="#fff"/>`).join("");
  const happy = line(`M${el - 6} ${ey + 2}q6-9 12 0M${er - 6} ${ey + 2}q6-9 12 0`);
  const shut = line(`M${el - 6} ${ey}q6 6 12 0M${er - 6} ${ey}q6 6 12 0`);
  const cheeks = `<ellipse cx="${el - 9}" cy="${cy}" rx="6" ry="3.8" fill="#ff8fa3"/><ellipse cx="${er + 9}" cy="${cy}" rx="6" ry="3.8" fill="#ff8fa3"/>`;
  const smile = line(`M52 ${my}q8 8 16 0`);
  const grin = `<path d="M50 ${my - 2}h20q-2 14-10 14t-10-14z" fill="#171b2e" ${O}/><path d="M54 ${my + 8}q6-5 12 0q-6 5-12 0z" fill="#ff8fa3"/>`;
  const oh = `<ellipse cx="60" cy="${my + 3}" rx="4.5" ry="5.5" fill="#171b2e"/>`;
  const wavy = line(`M50 ${my + 3}q5-6 10 0t10 0`);
  const arm = (d: string, x: number, y: number) => line(d, 4.5) + dot(x, y, 6.5, c.hand);
  const hand = (x: number, y: number) => dot(x, y, 6.5, c.hand);
  const face = (e: string, mouth: string) => c.body + e + cheeks + c.over() + mouth;
  const up = arm("M28 72q-16-6-17-26", 11, 44) + arm("M92 72q16-6 17-26", 109, 44);

  return {
    wave: arm("M27 80q-13 2-14 14", 13, 95) + arm("M93 72q13-6 13-24", 106, 46) + face(open(), smile) + spark(104, 22, .8),
    cheer: up + face(happy, grin) + spark(16, 18) + spark(104, 16, .7, "#ff8fa3") + spark(110, 94, .6),
    think: face(open(ey - 2) + line(`M${el - 6} ${ey - 13}l12-3M${er - 6} ${ey - 14}l12 5`), wavy) + arm("M94 96q-8 8-22 2", 70, 98) + word(96, 34, 34, "?", "#ffd23f"),
    love: face(happy, smile) + hand(45, 100) + hand(75, 100) + heart(60, 103, 1.2) + heart(14, 34, .8) + heart(108, 26, .65),
    sleep: face(shut, oh) + word(86, 40, 17, "z", "#7c8cff") + word(98, 24, 24, "Z", "#7c8cff"),
    read: face(open(), "") + shape("M18 84q22-8 42 4q20-12 42-4v26q-22-7-42 4q-20-11-42-4z", "#fff") + line("M60 88v26M28 92q10-2 22 3M28 101q10-2 22 3M70 95q10-5 22-3M70 104q10-5 22-3", 2.2) + hand(18, 97) + hand(102, 97),
    write: face(open(), smile) + shape("M12 94h60v20H12z", "#fff") + line("M20 102h30M20 108h20", 2.2) + `<g transform="rotate(38 88 86)">${shape("M81 60h14v38l-7 14l-7-14z", "#ffd23f")}${shape("M81 54h14v8H81z", "#ff8fa3")}<path d="M85 105l3 7l3-7z" fill="#171b2e"/></g>` + hand(85, 86),
    party: up + face(happy, grin) + shape("M44 30L60 -2L76 30Q60 38 44 30Z", "#ff5d73") + line("M51 18l18 6M55 9l10 3", 2.4) + dot(60, 0, 5, "#ffd23f") + spark(14, 20, .7, "#7bdcab") + spark(108, 70, .6),
    relax: face(shut, smile) + shape("M70 88h28v14q0 10-14 10t-14-10z", "#fff") + line("M98 92q12 0 8 9q-2 5-9 4", 3) + line("M78 80q-5-6 0-11M88 80q-5-6 0-11", 2.2) + hand(70, 101),
    oops: face(line(`M${el - 5} ${ey - 5}l10 10M${el + 5} ${ey - 5}l-10 10M${er - 5} ${ey - 5}l10 10M${er + 5} ${ey - 5}l-10 10`), wavy) + shape("M92 40q10 12 0 17q-10-5 0-17z", "#8fd3ff"),
    search: face(open(), oh) + dot(88, 82, 17, "rgba(190,230,255,.75)") + line("M100 95l12 15", 7) + line("M80 76q4-6 11-5", 2.4) + hand(108, 106),
  };
}

const happyEyes = (l: number, r: number, y: number) => line(`M${l - 5} ${y + 2}q5-8 10 0M${r - 5} ${y + 2}q5-8 10 0`);
const OBJECTS = {
  sprout: line("M60 62V38") + shape("M60 44C40 46 30 34 30 20c18-2 30 8 30 24Z", "#4cc38a") + shape("M60 40c2-18 14-26 32-24-1 18-14 27-32 24Z", "#7bdcab") + `<rect x="29" y="58" width="62" height="14" rx="6" fill="#ff8a5c" ${O}/>` + shape("M36 72h48l-5 30q-1 6-8 6H49q-7 0-8-6Z", "#f26b3a") + happyEyes(50, 70, 85) + line("M55 94q5 5 10 0"),
  ten: dot(60, 60, 46, "#fff") + `<path d="M88 28C70 10 28 18 20 52c-8 36 30 56 60 46 28-10 32-46 12-66" fill="none" stroke="#e2484d" stroke-width="5" stroke-linecap="round"/><text x="60" y="75" text-anchor="middle" font-family="Bricolage Grotesque,sans-serif" font-weight="800" font-size="46" fill="#e2484d">10</text><path d="M40 86q20 7 40-3" fill="none" stroke="#e2484d" stroke-width="4" stroke-linecap="round"/>`,
  fire: shape("M62 10c6 18 36 30 36 62a38 36 0 0 1-76 0c0-16 8-26 16-32 0 10 4 15 9 17-4-20 4-37 15-47Z", "#ff7a2f") + `<path d="M60 54c4 12 22 18 22 34a22 18 0 0 1-44 0c0-14 16-18 22-34Z" fill="#ffd23f"/>` + happyEyes(48, 72, 78) + line("M52 87q8 9 16 0"),
  cup: line("M32 26H16c0 18 7 28 22 28M88 26h16c0 18-7 28-22 28", 5) + shape("M30 16h60v30c0 20-13 34-30 34S30 66 30 46Z", "#ffd23f") + `<path d="M38 24v22q0 12 8 20" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round"/>` + shape("M52 80h16v14H52z", "#f0b400") + `<rect x="36" y="94" width="48" height="14" rx="5" fill="#4a63f0" ${O}/>` + happyEyes(50, 72, 42) + line("M54 53q7 8 14 0"),
  medal: shape("M38 8h18l12 40H50zM82 8H64L52 48h18z", "#e2484d") + dot(60, 76, 34, "#ffd23f") + `<circle cx="60" cy="76" r="23" fill="none" stroke="#f0a500" stroke-width="4"/>` + shape("M60 60l5 11 12 1-9 8 3 12-11-6-11 6 3-12-9-8 12-1z", "#fff"),
  rocket: shape("M38 66L22 90l22-6zM82 66l16 24-22-6z", "#e2484d") + shape("M60 6c24 18 28 48 18 78H42C32 54 36 24 60 6Z", "#fff") + shape("M60 6c10 7 16 16 19 25H41c3-9 9-18 19-25Z", "#e2484d") + dot(60, 50, 13, "#8fd3ff") + shape("M46 84h28l-4 10H50z", "#8a90a8") + shape("M50 96q10 28 20 0z", "#ffd23f"),
  books: `<rect x="22" y="80" width="80" height="24" rx="6" fill="#4a63f0" ${O}/><rect x="14" y="56" width="82" height="24" rx="6" fill="#4cc38a" ${O}/><rect x="28" y="32" width="72" height="24" rx="6" fill="#ff8a5c" ${O}/>` + line("M34 80v24M26 56v24M40 32v24", 2.4) + happyEyes(60, 80, 43) + line("M65 49q5 4 10 0") + shape("M60 32q-3-18 12-22q6 14-12 22z", "#7bdcab"),
  crown: shape("M18 90L12 34l28 24 20-40 20 40 28-24-6 56z", "#ffd23f") + `<rect x="18" y="90" width="84" height="16" rx="5" fill="#f0a500" ${O}/>` + dot(12, 34, 6, "#ff5d73") + dot(60, 18, 6, "#4a63f0") + dot(108, 34, 6, "#4cc38a") + happyEyes(47, 73, 70) + line("M52 78q8 8 16 0"),
};

export const STICKERS = { ...OBJECTS, ...poses(CAPY) };
