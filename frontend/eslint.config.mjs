import nextVitals from "eslint-config-next/core-web-vitals";
import nextTypescript from "eslint-config-next/typescript";

const config = [
  ...nextVitals,
  ...nextTypescript,
  { ignores: [".next/**", "out/**", "next-env.d.ts", "playwright-report/**", "test-results/**"] },
  // Static export has no image optimiser, so next/image would add script without benefit.
  { rules: { "@next/next/no-img-element": "off" } },
];

export default config;
