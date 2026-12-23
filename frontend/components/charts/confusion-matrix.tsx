import { CLASS_KEYS, model } from "@/lib/model";
import { percent } from "@/lib/utils";

/** One sequential hue. Every cell prints its count, so colour is never the only channel. */
export function ConfusionMatrix() {
  const matrix = model.metrics.confusion_matrix;
  const names = CLASS_KEYS.map((key) => model.display_names[key]);
  return (
    <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Confusion matrix">
      <table className="w-full min-w-md border-separate border-spacing-0.5 text-center">
        <caption className="mb-3 text-left text-ink-soft">
          Rows show the true class, columns show what the model said.
        </caption>
        <thead>
          <tr>
            <td />
            {names.map((name) => (
              <th key={name} scope="col" className="px-2 pb-2 font-semibold">
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {matrix.map((row, actual) => {
            const total = row.reduce((sum, count) => sum + count, 0);
            return (
              <tr key={names[actual]}>
                <th scope="row" className="pr-4 text-left font-semibold">
                  {names[actual]}
                </th>
                {row.map((count, predicted) => {
                  const share = count / total;
                  return (
                    <td
                      key={predicted}
                      title={`${count} of ${total} (${percent(share)}) ${names[actual]} photos called ${names[predicted]}`}
                      className="h-18 rounded-sm text-xl font-semibold"
                      style={{
                        background: `color-mix(in oklab, #1f5c3c ${Math.round(share * 100)}%, #e9efe4)`,
                        color: share > 0.45 ? "#fffdf8" : "#1a2a20",
                      }}
                    >
                      {count}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
