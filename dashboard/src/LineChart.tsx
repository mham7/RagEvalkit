import { useState } from "react";

export interface Series {
  name: string;
  color: string;
  values: (number | null)[];
}

interface Props {
  title: string;
  labels: string[];
  series: Series[];
  max: number;
  format: (v: number) => string;
}

const W = 640;
const H = 220;
const PAD = { top: 12, right: 16, bottom: 24, left: 52 };

export default function LineChart({ title, labels, series, max, format }: Props) {
  const [active, setActive] = useState<number | null>(null);
  const innerW = W - PAD.left - PAD.right;
  const innerH = H - PAD.top - PAD.bottom;
  const step = labels.length > 1 ? innerW / (labels.length - 1) : 0;
  const x = (i: number) => PAD.left + (labels.length > 1 ? i * step : innerW / 2);
  const y = (v: number) => PAD.top + innerH * (1 - v / max);
  const shown = active ?? labels.length - 1;

  return (
    <figure className="card">
      <figcaption>{title}</figcaption>
      {series.length > 1 && (
        <ul className="legend">
          {series.map((s) => (
            <li key={s.name}>
              <span className="swatch" style={{ background: s.color }} />
              {s.name}
            </li>
          ))}
        </ul>
      )}
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={title} onMouseLeave={() => setActive(null)}>
        {[0, 0.25, 0.5, 0.75, 1].map((f) => (
          <g key={f}>
            <line className="grid" x1={PAD.left} x2={W - PAD.right} y1={y(f * max)} y2={y(f * max)} />
            <text className="tick" x={PAD.left - 8} y={y(f * max) + 4} textAnchor="end">
              {format(f * max)}
            </text>
          </g>
        ))}
        <text className="tick" x={x(0)} y={H - 6} textAnchor={labels.length > 1 ? "start" : "middle"}>
          {labels[0]}
        </text>
        {labels.length > 1 && (
          <text className="tick" x={W - PAD.right} y={H - 6} textAnchor="end">
            {labels[labels.length - 1]}
          </text>
        )}
        {active !== null && <line className="crosshair" x1={x(active)} x2={x(active)} y1={PAD.top} y2={PAD.top + innerH} />}
        {series.map((s) => {
          const points = s.values.flatMap((v, i) => (v === null ? [] : [{ i, v }]));
          return (
            <g key={s.name}>
              <polyline fill="none" stroke={s.color} strokeWidth={2} points={points.map((p) => `${x(p.i)},${y(p.v)}`).join(" ")} />
              {points.map((p) => (
                <circle key={p.i} cx={x(p.i)} cy={y(p.v)} r={4} fill={s.color} className="dot" />
              ))}
            </g>
          );
        })}
        {labels.map((label, i) => (
          <rect
            key={i}
            x={x(i) - (step || innerW) / 2}
            y={PAD.top}
            width={step || innerW}
            height={innerH}
            fill="transparent"
            tabIndex={0}
            aria-label={`${label}: ${series.map((s) => `${s.name} ${s.values[i] === null ? "n/a" : format(s.values[i]!)}`).join(", ")}`}
            onMouseEnter={() => setActive(i)}
            onFocus={() => setActive(i)}
            onBlur={() => setActive(null)}
          />
        ))}
      </svg>
      <p className="readout">
        {labels[shown]}:{" "}
        {series.map((s) => `${s.name} ${s.values[shown] === null ? "n/a" : format(s.values[shown]!)}`).join(" · ")}
      </p>
    </figure>
  );
}
