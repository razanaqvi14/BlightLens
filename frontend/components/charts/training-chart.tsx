"use client";

import { useState, type PointerEvent } from "react";
import { percent } from "@/lib/utils";

const WIDTH = 640;
const HEIGHT = 300;
const PAD = { top: 16, right: 16, bottom: 40, left: 48 };
const SERIES = [
  { key: "train", name: "Training", color: "#1f7a4d" },
  { key: "val", name: "Validation", color: "#8f3a86" },
] as const;

/** Accuracy per epoch, with a crosshair and a table for the same data. */
export function TrainingChart({ train, val }: { train: number[]; val: number[] }) {
  const [active, setActive] = useState<number | null>(null);
  const data = { train, val };
  const last = train.length - 1;
  const floor = Math.floor(Math.min(...train, ...val) * 10) / 10;
  const x = (epoch: number) => PAD.left + (epoch / last) * (WIDTH - PAD.left - PAD.right);
  const y = (value: number) =>
    PAD.top + ((1 - value) / (1 - floor)) * (HEIGHT - PAD.top - PAD.bottom);
  const ticks = Array.from({ length: Math.round((1 - floor) * 10) + 1 }, (_, i) => floor + i / 10);
  const step = Math.max(1, Math.ceil(train.length / 7));

  const move = (event: PointerEvent<SVGSVGElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const position = ((event.clientX - box.left) / box.width) * WIDTH;
    const ratio = (position - PAD.left) / (WIDTH - PAD.left - PAD.right);
    setActive(Math.min(last, Math.max(0, Math.round(ratio * last))));
  };

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1">
        <ul className="flex gap-5">
          {SERIES.map(({ key, name, color }) => (
            <li key={key} className="flex items-center gap-2">
              <span className="h-0.5 w-5" style={{ background: color }} aria-hidden />
              {name}
            </li>
          ))}
        </ul>
        <p className="min-h-7 text-ink-soft tabular-nums" aria-hidden>
          {active !== null &&
            `Epoch ${active + 1}: ${percent(train[active] ?? 0)} training, ${percent(val[active] ?? 0)} validation`}
        </p>
      </div>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-label={`Accuracy over ${train.length} epochs. Validation accuracy ends at ${percent(val[last] ?? 0)}.`}
        className="mt-3 w-full touch-pan-y"
        onPointerMove={move}
        onPointerLeave={() => setActive(null)}
      >
        {ticks.map((tick) => (
          <g key={tick}>
            <line x1={PAD.left} x2={WIDTH - PAD.right} y1={y(tick)} y2={y(tick)} stroke="#ddd5c2" />
            <text x={PAD.left - 10} y={y(tick) + 4} textAnchor="end" fontSize="13" fill="#4d5a4f">
              {percent(tick, 0)}
            </text>
          </g>
        ))}
        {train.map(
          (_, epoch) =>
            epoch % step === 0 && (
              <text
                key={epoch}
                x={x(epoch)}
                y={HEIGHT - 18}
                textAnchor="middle"
                fontSize="13"
                fill="#4d5a4f"
              >
                {epoch + 1}
              </text>
            ),
        )}
        <text
          x={(PAD.left + WIDTH) / 2}
          y={HEIGHT - 1}
          textAnchor="middle"
          fontSize="13"
          fill="#4d5a4f"
        >
          Epoch
        </text>
        {active !== null && (
          <line
            x1={x(active)}
            x2={x(active)}
            y1={PAD.top}
            y2={HEIGHT - PAD.bottom}
            stroke="#8d8571"
          />
        )}
        {SERIES.map(({ key, color }) => (
          <g key={key}>
            <polyline
              points={data[key].map((value, epoch) => `${x(epoch)},${y(value)}`).join(" ")}
              fill="none"
              stroke={color}
              strokeWidth="2"
              strokeLinejoin="round"
              strokeLinecap="round"
            />
            {active !== null && (
              <circle
                cx={x(active)}
                cy={y(data[key][active] ?? 0)}
                r="5"
                fill={color}
                stroke="#fffdf8"
                strokeWidth="2"
              />
            )}
          </g>
        ))}
      </svg>
      <details className="mt-3">
        <summary className="inline-block py-2 prose-link">Show as table</summary>
        <div
          className="mt-2 max-h-72 overflow-y-auto"
          tabIndex={0}
          role="region"
          aria-label="Accuracy per epoch"
        >
          <table className="w-full max-w-md text-left tabular-nums">
            <thead>
              <tr className="border-b border-line">
                <th className="py-2 font-semibold">Epoch</th>
                <th className="font-semibold">Training</th>
                <th className="font-semibold">Validation</th>
              </tr>
            </thead>
            <tbody>
              {train.map((value, epoch) => (
                <tr key={epoch} className="border-b border-line">
                  <td className="py-1.5">{epoch + 1}</td>
                  <td>{percent(value)}</td>
                  <td>{percent(val[epoch] ?? 0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}
