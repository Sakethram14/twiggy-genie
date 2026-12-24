/**
 * Every dish, drawn from above on a steel plate. The dataset has no photos, so the picture is worked out
 * from the dish's name: the same dish always looks the same.
 */
import type { ReactNode } from "react";

type Draw = (random: () => number) => ReactNode;

/** A small repeatable random generator, so scattered rice grains do not move on every render. */
function seeded(text: string) {
  let state = 7;
  for (const char of text) state = (state * 31 + char.charCodeAt(0)) >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 2 ** 32;
  };
}

/** `count` points spread evenly over a disc, in a slightly shaken spiral. */
function scatter(random: () => number, count: number, radius: number, cx = 60, cy = 60) {
  return Array.from({ length: count }, (_, i) => {
    const r = radius * Math.sqrt((i + 0.5) / count);
    const angle = i * 2.39996 + random() * 0.5;
    return { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle), turn: random() * 180, pick: random() };
  });
}
const choose = <T,>(from: readonly T[], at: number) => from[Math.floor(at * from.length)] as T;

// --- plates and bowls -----------------------------------------------------------------------

const Plate = () => (
  <>
    <circle cx="60" cy="60" r="56" fill="#c3cbd0" />
    <circle cx="60" cy="59" r="55" fill="#e4e9ec" />
    <circle cx="60" cy="60" r="47" fill="#cfd6da" />
    <circle cx="60" cy="60.8" r="46" fill="#edf1f3" />
    <path d="M22 38a45 45 0 0 1 30-23" stroke="#fff" strokeWidth="3" strokeLinecap="round" fill="none" />
  </>
);
const Bowl = ({ fill, rim = "#e8ecee", x = 60, y = 60, r = 50 }: { fill: string; rim?: string; x?: number; y?: number; r?: number }) => (
  <>
    <circle cx={x} cy={y + r * 0.04} r={r} fill="#0000001f" />
    <circle cx={x} cy={y} r={r} fill={rim} />
    <circle cx={x} cy={y} r={r * 0.86} fill="#00000026" />
    <circle cx={x} cy={y + r * 0.03} r={r * 0.83} fill={fill} />
  </>
);
const Kadhai = ({ gravy }: { gravy: string }) => (
  <>
    <rect x="1" y="50" width="118" height="20" rx="9" fill="#8d5a34" />
    <rect x="8" y="55" width="104" height="10" rx="5" fill="#5f3a20" />
    <circle cx="60" cy="61" r="49" fill="#7a4a29" />
    <circle cx="60" cy="59.5" r="49" fill="#b87a4b" />
    <circle cx="60" cy="60" r="44" fill="#6d4124" />
    <circle cx="60" cy="61" r="42" fill={gravy} />
    <path d="M27 44a37 37 0 0 1 22-19" stroke="#ffffff40" strokeWidth="4" strokeLinecap="round" fill="none" />
  </>
);
const BananaLeaf = () => (
  <g transform="rotate(-24 60 60)">
    <rect x="8" y="33" width="104" height="54" rx="27" fill="#3f8a45" />
    <rect x="8" y="33" width="104" height="27" rx="20" fill="#55a052" opacity=".7" />
    <path d="M10 60h100" stroke="#cfe3a4" strokeWidth="2" />
    {[24, 38, 52, 66, 80, 94].map((x) => (
      <path key={x} d={`M${x} 60l9-24M${x} 60l9 24`} stroke="#2f7238" strokeWidth="1" opacity=".6" />
    ))}
  </g>
);

// --- garnish --------------------------------------------------------------------------------

const Coriander = ({ x, y, turn = 0, size = 1 }: { x: number; y: number; turn?: number; size?: number }) => (
  <g transform={`translate(${x} ${y}) rotate(${turn}) scale(${size})`} fill="#3c8b3a">
    <circle r="2.6" cx="0" cy="-2.6" />
    <circle r="2.6" cx="-2.5" cy="1.2" />
    <circle r="2.6" cx="2.5" cy="1.2" fill="#56a64b" />
  </g>
);
const Lemon = ({ x, y, turn = 0 }: { x: number; y: number; turn?: number }) => (
  <g transform={`translate(${x} ${y}) rotate(${turn})`}>
    <path d="M-10 0a10 10 0 0 0 20 0z" fill="#e9b80c" />
    <path d="M-8 0a8 8 0 0 0 16 0z" fill="#fbe46a" />
    <path d="M0 0v7M0 0l-5 5M0 0l5 5" stroke="#fff7c9" strokeWidth="1.2" />
  </g>
);
const Swirl = ({ color = "#fff3dc" }: { color?: string }) => (
  <path
    d="M60 60c4-5 12-1 10 6s-15 9-20 0 2-22 15-22 24 13 19 27"
    fill="none"
    stroke={color}
    strokeWidth="3.2"
    strokeLinecap="round"
    opacity=".9"
  />
);
const Cube = ({ x, y, turn, fill, size = 11 }: { x: number; y: number; turn: number; fill: string; size?: number }) => (
  <g transform={`translate(${x} ${y}) rotate(${turn})`}>
    <rect x={-size / 2} y={-size / 2 + 1.5} width={size} height={size} rx="2" fill="#0000002e" />
    <rect x={-size / 2} y={-size / 2} width={size} height={size} rx="2" fill={fill} />
    <rect x={-size / 2 + 1.5} y={-size / 2 + 1.5} width={size - 5} height="2" rx="1" fill="#ffffff73" />
  </g>
);
const Ball = ({ x, y, r, fill }: { x: number; y: number; r: number; fill: string }) => (
  <>
    <circle cx={x} cy={y + 1.6} r={r} fill="#0000002e" />
    <circle cx={x} cy={y} r={r} fill={fill} />
    <ellipse cx={x - r * 0.3} cy={y - r * 0.4} rx={r * 0.35} ry={r * 0.2} fill="#ffffff80" />
  </>
);

// --- dishes ---------------------------------------------------------------------------------

const dosa =
  (filling: string): Draw =>
  () => (
    <>
      <Plate />
      <BananaLeaf />
      <g transform="rotate(-24 60 60)">
        <rect x="15" y="49" width="76" height="27" rx="13" fill="#0000002b" />
        <rect x="15" y="46" width="76" height="27" rx="13" fill="#cf8526" />
        <rect x="16" y="46" width="74" height="16" rx="8" fill="#eab04e" />
        <path d="M28 49l5 20M41 48l5 23M54 48l5 23M67 48l5 23" stroke="#b46d18" strokeWidth="1.6" opacity=".45" />
        <ellipse cx="88" cy="59.5" rx="5" ry="12.5" fill="#a8621a" />
        <ellipse cx="88" cy="59.5" rx="3" ry="8.5" fill={filling} />
      </g>
      <Bowl x={91} y={84} r={14} fill="#f4f1e4" />
      <Coriander x={91} y={84} size={0.8} />
      <Bowl x={63} y={97} r={12} fill="#d9641e" />
    </>
  );

const idli: Draw = () => (
  <>
    <Plate />
    {[
      [44, 42],
      [36, 70],
      [65, 62],
    ].map(([x, y]) => (
      <g key={x}>
        <circle cx={x} cy={(y ?? 0) + 2} r="16" fill="#0000001f" />
        <circle cx={x} cy={y} r="16" fill="#e6e4dc" />
        <circle cx={x} cy={(y ?? 0) - 0.8} r="14" fill="#fbfaf5" />
      </g>
    ))}
    <Bowl x={86} y={37} r={17} fill="#d8661d" />
    <Coriander x={83} y={35} size={0.8} />
    <Coriander x={91} y={41} turn={60} size={0.7} />
    <Bowl x={86} y={83} r={12} fill="#f1efdf" />
  </>
);

const vada: Draw = () => (
  <>
    <Plate />
    {[
      [42, 44],
      [44, 78],
      [73, 58],
    ].map(([x, y]) => (
      <g key={y}>
        <circle cx={x} cy={(y ?? 0) + 2} r="17" fill="#0000002b" />
        <circle cx={x} cy={y} r="17" fill="#b06a1f" />
        <circle cx={x} cy={(y ?? 0) - 1} r="14.5" fill="#d08a34" />
        <circle cx={x} cy={y} r="4.6" fill="#edf1f3" />
        <circle cx={x} cy={y} r="4.6" fill="none" stroke="#97571a" strokeWidth="1.6" />
      </g>
    ))}
    <Bowl x={90} y={88} r={13} fill="#f4f1e4" />
    <Bowl x={88} y={29} r={12} fill="#4d8f3d" />
  </>
);

const mound =
  (base: string, bits: readonly string[], rim?: string): Draw =>
  (random) => (
    <>
      <Bowl fill={base} rim={rim} />
      {scatter(random, 64, 38).map((p, i) => (
        <rect
          key={i}
          x={p.x - 2.4}
          y={p.y - 1.4}
          width={3 + p.pick * 3}
          height="2.8"
          rx="1.4"
          fill={choose(bits, p.pick)}
          transform={`rotate(${p.turn} ${p.x} ${p.y})`}
        />
      ))}
      <Coriander x={50} y={48} />
      <Coriander x={72} y={66} turn={70} />
      <Coriander x={55} y={76} turn={20} size={0.8} />
    </>
  );

type Topping = "egg" | "chicken" | "mutton" | "paneer" | "veg" | "none";
const rice =
  (grains: readonly string[], topping: Topping): Draw =>
  (random) => (
    <>
      <Bowl fill={grains[0] ?? "#f3d28a"} rim="#a9662f" />
      {scatter(random, 130, 40).map((p, i) => (
        <rect
          key={i}
          x={p.x - 3.4}
          y={p.y - 0.9}
          width="6.8"
          height="1.9"
          rx=".95"
          fill={choose(grains, p.pick)}
          transform={`rotate(${p.turn} ${p.x} ${p.y})`}
        />
      ))}
      {topping === "egg" &&
        [
          [48, 48],
          [74, 58],
          [52, 77],
        ].map(([x, y], i) => (
          <g key={i} transform={`translate(${x} ${y}) rotate(${i * 50})`}>
            <ellipse cy="1.4" rx="11" ry="8.6" fill="#0000002b" />
            <ellipse rx="11" ry="8.6" fill="#fffdf6" />
            <circle r="4.8" fill="#f2a81d" />
          </g>
        ))}
      {(topping === "chicken" || topping === "mutton") &&
        [
          [47, 49, 10],
          [75, 55, 80],
          [57, 77, 150],
        ].map(([x, y, turn]) => (
          <g key={x} transform={`translate(${x} ${y}) rotate(${turn})`}>
            <rect x="6" y="-2.2" width="13" height="4.4" rx="2.2" fill="#f6ead2" />
            <ellipse cy="1.6" rx="12" ry="9" fill="#0000002b" />
            <ellipse rx="12" ry="9" fill={topping === "mutton" ? "#6b3216" : "#b4571b"} />
            <ellipse cx="-3" cy="-3" rx="5" ry="2.4" fill="#ffffff40" />
          </g>
        ))}
      {topping === "paneer" &&
        scatter(random, 6, 28).map((p, i) => <Cube key={i} x={p.x} y={p.y} turn={p.turn} fill="#fbeecb" size={12} />)}
      {(topping === "veg" || topping === "none") &&
        scatter(random, topping === "veg" ? 16 : 6, 34).map((p, i) => (
          <circle key={i} cx={p.x} cy={p.y} r="2.8" fill={choose(["#4f9c3f", "#e2732c", "#74b84d"], p.pick)} />
        ))}
      <Coriander x={62} y={58} size={1.1} />
      <Coriander x={38} y={66} turn={90} size={0.9} />
      <Coriander x={80} y={76} turn={40} size={0.9} />
    </>
  );

const noodles: Draw = (random) => (
  <>
    <Bowl fill="#c88a3a" rim="#2d3b55" />
    {Array.from({ length: 17 }, (_, i) => {
      const y = 26 + i * 4.2;
      const half = Math.sqrt(Math.max(0, 40 ** 2 - (y - 60) ** 2)) - 1;
      const bend = 5 + random() * 7;
      return (
        <path
          key={i}
          d={`M${60 - half} ${y}q${half / 2} ${-bend} ${half} 0t${half} 0`}
          fill="none"
          stroke={i % 3 ? "#eebf6c" : "#dba04a"}
          strokeWidth="3.4"
          strokeLinecap="round"
        />
      );
    })}
    {scatter(random, 15, 33).map((p, i) => (
      <rect
        key={i}
        x={p.x - 5}
        y={p.y - 1.4}
        width="10"
        height="2.8"
        rx="1.4"
        fill={choose(["#d8431f", "#4a9a43", "#e98a25", "#8fc15a"], p.pick)}
        transform={`rotate(${p.turn} ${p.x} ${p.y})`}
      />
    ))}
  </>
);

type Chunk = "paneer" | "meat" | "ball" | "prawn" | "crab" | "none";
const curry =
  (gravy: string, chunk: Chunk, color: string, cream = false): Draw =>
  (random) => {
    const spots = scatter(random, chunk === "crab" ? 1 : 7, 29);
    return (
      <>
        <Kadhai gravy={gravy} />
        {scatter(random, 20, 38).map((p, i) => (
          <circle key={i} cx={p.x} cy={p.y} r={1 + p.pick * 1.6} fill="#ffffff2e" />
        ))}
        {spots.map((p, i) => {
          if (chunk === "paneer") return <Cube key={i} x={p.x} y={p.y} turn={p.turn} fill={color} size={14} />;
          if (chunk === "ball") return <Ball key={i} x={p.x} y={p.y} r={8.4} fill={color} />;
          if (chunk === "meat")
            return (
              <g key={i} transform={`translate(${p.x} ${p.y}) rotate(${p.turn})`}>
                <ellipse cy="1.6" rx="10.5" ry="7.6" fill="#0000002e" />
                <ellipse rx="10.5" ry="7.6" fill={color} />
                <ellipse cx="-3" cy="-2.4" rx="4" ry="1.8" fill="#ffffff4d" />
              </g>
            );
          if (chunk === "prawn")
            return (
              <g key={i} transform={`translate(${p.x} ${p.y}) rotate(${p.turn * 2})`} fill="none" strokeLinecap="round">
                <path d="M-6 5a8 8 0 1 1 11 2" stroke={color} strokeWidth="6.4" />
                <path d="M-6.5 1l3.4 1.6M-3-5l1.8 3.4M3.4-5.4L2-2" stroke="#ffffff8c" strokeWidth="1.3" />
              </g>
            );
          return null;
        })}
        {chunk === "crab" && (
          <g fill={color} stroke={color} strokeWidth="4" strokeLinecap="round" transform="translate(60 61)">
            <path d="M-17 4l-13 9M-18 0l-14 0M-16 9l-9 14M17 4l13 9M18 0l14 0M16 9l9 14" fill="none" />
            <path d="M-14-8c-10-3-14-10-11-17M14-8c10-3 14-10 11-17" fill="none" />
            <circle cx="-25" cy="-24" r="4" />
            <circle cx="25" cy="-24" r="4" />
            <ellipse rx="19" ry="14" stroke="none" />
            <ellipse cx="-6" cy="-5" rx="7" ry="3" fill="#ffffff59" stroke="none" />
          </g>
        )}
        {cream && <Swirl />}
        <Coriander x={43} y={40} />
        <Coriander x={82} y={70} turn={60} />
        <Coriander x={49} y={84} turn={120} size={0.8} />
      </>
    );
  };

const thali: Draw = (random) => (
  <>
    <Plate />
    <Bowl x={38} y={36} r={15} fill="#dd8f1d" />
    <Bowl x={66} y={27} r={14} fill="#a8381b" />
    <Bowl x={90} y={46} r={14} fill="#4c8c3c" />
    <Bowl x={92} y={76} r={12.5} fill="#fbfaf4" />
    <circle cx="41" cy="76" r="20" fill="#0000001f" />
    <circle cx="41" cy="74.5" r="20" fill="#e2b36b" />
    <circle cx="41" cy="74.5" r="17" fill="#eec88a" />
    {scatter(random, 9, 14, 41, 74).map((p, i) => (
      <circle key={i} cx={p.x} cy={p.y} r={1.2 + p.pick * 1.6} fill="#a96a28" opacity=".7" />
    ))}
    {scatter(random, 46, 13, 71, 73).map((p, i) => (
      <rect
        key={i}
        x={p.x - 3}
        y={p.y - 0.9}
        width="6"
        height="1.9"
        rx=".9"
        fill={p.pick > 0.5 ? "#fff" : "#f1ecdd"}
        transform={`rotate(${p.turn} ${p.x} ${p.y})`}
      />
    ))}
    <Coriander x={71} y={72} size={0.8} />
    <Lemon x={68} y={95} turn={-10} />
  </>
);

const flatbread =
  (withChole: boolean): Draw =>
  (random) => (
    <>
      <Plate />
      {[
        [48, 50],
        [56, 66],
      ].map(([x, y], n) => (
        <g key={n}>
          <circle cx={x} cy={(y ?? 0) + 2} r="26" fill="#00000026" />
          <circle cx={x} cy={y} r="26" fill="#d69a45" />
          <circle cx={x} cy={(y ?? 0) - 1} r="23.5" fill={withChole ? "#f0bf69" : "#e7b768"} />
          {scatter(random, 14, 20, x, y).map((p, i) => (
            <circle key={i} cx={p.x} cy={p.y} r={1.4 + p.pick * 2.4} fill="#a2611f" opacity=".55" />
          ))}
        </g>
      ))}
      {!withChole && <Cube x={55} y={62} turn={14} fill="#ffe98f" size={11} />}
      <Bowl x={89} y={83} r={withChole ? 19 : 14} fill={withChole ? "#7a3d17" : "#f6f3e8"} />
      {withChole &&
        scatter(random, 13, 13, 89, 83).map((p, i) => <Ball key={i} x={p.x} y={p.y} r={3.1} fill="#d19a4e" />)}
      <Bowl x={92} y={43} r={11} fill={withChole ? "#c64a86" : "#c23a19"} />
    </>
  );

const roll: Draw = () => (
  <>
    <Plate />
    {[-15, 15].map((shift) => (
      <g key={shift} transform={`rotate(-38 60 60) translate(0 ${shift})`}>
        <rect x="16" y="50" width="88" height="22" rx="11" fill="#00000026" />
        <rect x="16" y="47.5" width="88" height="22" rx="11" fill="#d9a04c" />
        <rect x="18" y="48.5" width="84" height="10" rx="5" fill="#efc277" />
        <path d="M66 47.5h28a11 11 0 0 1 0 22H66l5-5.5-5-5.5 5-5.500z" fill="#c9d1d6" />
        <path d="M74 47.500v22M82 47.500v22M90 48v21" stroke="#e9eef0" strokeWidth="2" />
        <ellipse cx="18" cy="58.5" rx="4.6" ry="10" fill="#8d4a1b" />
        <circle cx="18" cy="54" r="2.2" fill="#58a14c" />
        <circle cx="18.6" cy="60" r="2.4" fill="#d8431f" />
        <circle cx="17.5" cy="65" r="1.8" fill="#c95d9a" />
      </g>
    ))}
  </>
);

const Bun = ({ x, y, w = 30, h = 24 }: { x: number; y: number; w?: number; h?: number }) => (
  <g>
    <rect x={x - w / 2} y={y - h / 2 + 2} width={w} height={h} rx="8" fill="#00000026" />
    <rect x={x - w / 2} y={y - h / 2} width={w} height={h} rx="8" fill="#c97f2e" />
    <rect x={x - w / 2 + 2} y={y - h / 2 + 1} width={w - 4} height={h - 8} rx="7" fill="#e5a751" />
    <path d={`M${x - w / 4} ${y - h / 4}h${w / 3}`} stroke="#ffffff73" strokeWidth="2.5" strokeLinecap="round" />
  </g>
);
const pavBhaji: Draw = (random) => (
  <>
    <Plate />
    <Bowl x={45} y={60} r={29} fill="#cf4d17" />
    {scatter(random, 16, 21, 45, 60).map((p, i) => (
      <circle key={i} cx={p.x} cy={p.y} r="2" fill={choose(["#f0a13c", "#5aa04a", "#fff"], p.pick)} />
    ))}
    <Cube x={45} y={59} turn={20} fill="#ffe98f" size={10} />
    <Bun x={87} y={45} />
    <Bun x={88} y={73} />
    <Lemon x={67} y={96} turn={8} />
    <Coriander x={67} y={26} />
  </>
);
const stuffedBun =
  (filling: string, dots: string): Draw =>
  (random) => (
    <>
      <Plate />
      {[
        [43, 47],
        [75, 73],
      ].map(([x = 0, y = 0], n) => (
        <g key={n} transform={`rotate(-20 ${x} ${y})`}>
          <Bun x={x} y={y - 10} w={42} h={22} />
          <rect x={x - 22} y={y - 4} width="44" height="13" rx="6" fill={filling} />
          {scatter(random, 8, 17, x, y + 2).map((p, i) => (
            <circle key={i} cx={p.x} cy={y + 2 + (p.y - y - 2) * 0.24} r="2.1" fill={i % 2 ? dots : "#4f9c3f"} />
          ))}
          <rect x={x - 21} y={y + 7} width="42" height="11" rx="6" fill="#d8953f" />
        </g>
      ))}
      <Bowl x={84} y={34} r={13} fill="#4d8f3d" />
      <Bowl x={35} y={86} r={12} fill="#a52d15" />
    </>
  );

const paniPuri: Draw = () => (
  <>
    <Plate />
    {[
      [60, 25],
      [89, 42],
      [89, 77],
      [60, 95],
      [31, 77],
      [31, 42],
    ].map(([x = 0, y = 0]) => (
      <g key={`${x}${y}`}>
        <Ball x={x} y={y} r={13} fill="#dc9e42" />
        <circle cx={x} cy={y} r="5.5" fill="#7c4517" />
        <circle cx={x} cy={y} r="4" fill="#5b8d37" />
      </g>
    ))}
    <Bowl x={60} y={60} r={18} fill="#4f8c33" />
    <Coriander x={60} y={60} />
  </>
);

const salad =
  (extra: "paneer" | "chicken" | "quinoa"): Draw =>
  (random) => (
    <>
      <Bowl fill="#79b04c" rim="#f3f0e6" />
      {scatter(random, 15, 34).map((p, i) => (
        <ellipse
          key={i}
          cx={p.x}
          cy={p.y}
          rx="10"
          ry="5.5"
          fill={choose(["#5b9c3c", "#8cc25a", "#a5d272"], p.pick)}
          transform={`rotate(${p.turn} ${p.x} ${p.y})`}
        />
      ))}
      {extra === "quinoa" &&
        scatter(random, 60, 27).map((p, i) => <circle key={i} cx={p.x} cy={p.y} r="1.7" fill={choose(["#f2e2b8", "#dcbf80", "#b5532f"], p.pick)} />)}
      {[
        [41, 45],
        [82, 52],
        [64, 85],
        [47, 77],
      ].map(([x, y]) => (
        <g key={x}>
          <circle cx={x} cy={y} r="7" fill="#d23c1f" />
          <circle cx={x} cy={y} r="4.8" fill="#ee7a5a" />
        </g>
      ))}
      {extra === "paneer" && scatter(random, 6, 23).map((p, i) => <Cube key={i} x={p.x} y={p.y} turn={p.turn} fill="#f0a63f" size={13} />)}
      {extra === "chicken" &&
        [44, 54, 64, 74].map((x, i) => (
          <g key={x} transform={`rotate(-20 60 60)`}>
            <rect x={x - 4} y={46 + (i % 2) * 2} width="8.5" height="28" rx="4" fill="#c67a34" />
            <path d={`M${x - 2} ${53 + (i % 2) * 2}h5M${x - 2} ${61 + (i % 2) * 2}h5`} stroke="#6d3a13" strokeWidth="2" />
          </g>
        ))}
    </>
  );

const sweetBowl =
  (liquid: string, ball: string, count: number, r: number, topping: readonly string[]): Draw =>
  (random) => (
    <>
      <Bowl fill={liquid} rim="#f0ebe0" />
      {scatter(random, count, 24).map((p, i) => (
        <Ball key={i} x={p.x} y={p.y} r={r} fill={ball} />
      ))}
      {scatter(random, 14, 34).map((p, i) => (
        <rect
          key={i}
          x={p.x}
          y={p.y}
          width="5"
          height="2.2"
          rx="1"
          fill={choose(topping, p.pick)}
          transform={`rotate(${p.turn} ${p.x} ${p.y})`}
        />
      ))}
    </>
  );
const custard: Draw = (random) => (
  <>
    <Bowl fill="#f7d76b" rim="#f0ebe0" />
    {scatter(random, 17, 34).map((p, i) =>
      i % 3 ? (
        <Ball key={i} x={p.x} y={p.y} r={4.4} fill={choose(["#7a2a5e", "#c8341d", "#8fbf4d"], p.pick)} />
      ) : (
        <Cube key={i} x={p.x} y={p.y} turn={p.turn} fill={choose(["#fff1c9", "#f0913a"], p.pick)} size={8} />
      ),
    )}
  </>
);
const brownie: Draw = () => (
  <>
    <Plate />
    <g transform="rotate(-14 60 60)">
      <rect x="32" y="40" width="50" height="44" rx="5" fill="#0000002e" />
      <rect x="32" y="37" width="50" height="44" rx="5" fill="#3d1e10" />
      <rect x="34" y="38.5" width="46" height="34" rx="4" fill="#5c301b" />
      <path d="M40 48l10 5M64 44l9 7M44 66l11-4M66 66l8-5" stroke="#3d1e10" strokeWidth="2.4" strokeLinecap="round" />
    </g>
    <Ball x={76} y={47} r={16} fill="#fff6e2" />
    <path d="M63 41c6-10 20-11 26-1 2 5-2 6-4 3-2 6-6 5-7 1-3 7-8 4-8 0-3 3-7 1-7-3z" fill="#5c301b" />
  </>
);
const chikki: Draw = (random) => (
  <>
    <Plate />
    {[
      [44, 48, -12],
      [70, 74, 10],
    ].map(([x = 0, y = 0, turn], n) => (
      <g key={n} transform={`rotate(${turn} ${x} ${y})`}>
        <rect x={x - 24} y={y - 15} width="48" height="34" rx="4" fill="#0000002b" />
        <rect x={x - 24} y={y - 17} width="48" height="34" rx="4" fill="#a45a17" />
        {scatter(random, 22, 24, x, y).map((p, i) => (
          <ellipse
            key={i}
            cx={Math.max(x - 20, Math.min(x + 20, p.x))}
            cy={Math.max(y - 13, Math.min(y + 13, p.y))}
            rx="3.6"
            ry="2.6"
            fill={p.pick > 0.5 ? "#edc588" : "#dba75d"}
          />
        ))}
      </g>
    ))}
  </>
);
const fishFry: Draw = () => (
  <>
    <Plate />
    {[-14, 14].map((shift) => (
      <g key={shift} transform={`rotate(-26 60 60) translate(0 ${shift})`}>
        <path d="M22 62c14-17 42-17 58-3l15-9c2 6 2 16 0 21l-15-8C64 78 36 78 22 62z" fill="#00000026" />
        <path d="M22 60c14-17 42-17 58-3l15-9c2 6 2 16 0 21l-15-8C64 76 36 76 22 60z" fill="#c9651c" />
        <path d="M28 57c12-10 34-11 48-2" stroke="#ee9f4c" strokeWidth="4" strokeLinecap="round" fill="none" />
        <path d="M44 53l4 13M55 52l4 14M66 54l3 11" stroke="#8c3f0f" strokeWidth="2" strokeLinecap="round" />
        <circle cx="31" cy="59.5" r="1.9" fill="#3d1e10" />
      </g>
    ))}
    <Lemon x={86} y={88} turn={-20} />
    <Coriander x={33} y={32} />
    <Coriander x={40} y={27} turn={50} size={0.8} />
  </>
);

const SAFFRON = ["#f3cd7c", "#fbe6b4", "#f0a93a", "#fff4d8"] as const;
const DISHES: Record<string, Draw> = {
  "Aloo Paratha": flatbread(false),
  "Bhel Puri": mound("#d9a24f", ["#f3d79a", "#c8341d", "#5aa04a", "#a45a17", "#fff2cf"], "#f0ebe0"),
  "Butter Chicken": curry("#dd6a22", "meat", "#c8803b", true),
  "Chettinad Chicken": curry("#7a3414", "meat", "#a65a28"),
  "Chicken Kathi Roll": roll,
  "Chilli Paneer": curry("#a92a14", "paneer", "#f6dfae"),
  "Chocolate Brownie": brownie,
  "Chole Bhature": flatbread(true),
  "Crab Masala": curry("#c04a1a", "crab", "#e2632b"),
  Dabeli: stuffedBun("#a8481d", "#f0c66a"),
  "Dal Makhani": curry("#5e2a17", "none", "", true),
  "Egg Biryani": rice(SAFFRON, "egg"),
  "Egg Fried Rice": rice(["#f6e3b0", "#fff6dc", "#eccb7d"], "egg"),
  "Fish Fry": fishFry,
  "Fruit Custard": custard,
  "Grilled Chicken Bowl": salad("chicken"),
  "Gulab Jamun": sweetBowl("#c9772a", "#7d3412", 5, 12, ["#8fbf4d", "#f6e3b0"]),
  "Hyderabadi Chicken Biryani": rice(SAFFRON, "chicken"),
  "Idli Sambar": idli,
  "Jeera Rice": rice(["#fbf6e6", "#fff", "#8a5a2b", "#f3ead0"], "none"),
  "Kadai Paneer": curry("#c2571d", "paneer", "#fbeecb"),
  "Kung Pao Chicken": curry("#8a2a12", "meat", "#d18a3e"),
  "Lemon Rice": rice(["#f6d848", "#fbe887", "#e9bd22"], "none"),
  "Masala Dosa": dosa("#e8c04a"),
  "Medu Vada": vada,
  "Millet Khichdi": mound("#dcae3e", ["#f3d376", "#c98f27", "#5aa04a", "#e2732c"]),
  "Mutton Biryani": rice(SAFFRON, "mutton"),
  "Mysore Masala Dosa": dosa("#c8341d"),
  "Paneer Biryani": rice(SAFFRON, "paneer"),
  "Paneer Butter Masala": curry("#e0661b", "paneer", "#fdf0cd", true),
  "Paneer Tikka Salad": salad("paneer"),
  "Pani Puri": paniPuri,
  "Pav Bhaji": pavBhaji,
  "Peanut Chikki": chikki,
  "Prawn Curry": curry("#d9781f", "prawn", "#f08a5d"),
  "Quinoa Salad": salad("quinoa"),
  Rasmalai: sweetBowl("#fbeeb8", "#fff8dc", 5, 12, ["#7fae3e", "#e08a1e"]),
  "Rava Upma": mound("#ecd9a4", ["#fff3cf", "#d9b964", "#4f9c3f", "#e2732c"]),
  "Rogan Josh": curry("#8f1f0f", "meat", "#6b3216"),
  "Schezwan Fried Rice": rice(["#e58a3c", "#f0ae68", "#c8431d"], "veg"),
  "Sprouts Chaat": mound("#9dbd58", ["#d9e8a6", "#6f9c37", "#d23c1f", "#fff"], "#f0ebe0"),
  "Vada Pav": stuffedBun("#d99a35", "#c8341d"),
  "Veg Dum Biryani": rice(SAFFRON, "veg"),
  "Veg Hakka Noodles": noodles,
  "Veg Manchurian": curry("#6e2c12", "ball", "#9c4d1f"),
  "Veg Thali": thali,
};

/** Names come with a size, as in "Masala Dosa (Large)". A dish we have no drawing for gets a covered thali. */
export function DishArt({ name, className = "" }: { name: string; className?: string }) {
  const kind = name.split(" (")[0] ?? name;
  const draw = DISHES[kind] ?? thali;
  return (
    <svg viewBox="0 0 120 120" aria-hidden="true" className={className}>
      {draw(seeded(kind))}
    </svg>
  );
}
export const DRAWN = Object.keys(DISHES);
