import type { NextConfig } from "next";

// A site built without the API address would deploy fine and then never work.
if (process.env.RENDER && !process.env.NEXT_PUBLIC_API_URL) {
  throw new Error("Set NEXT_PUBLIC_API_URL to the public URL of the backend before building.");
}

const config: NextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  reactStrictMode: true,
  poweredByHeader: false,
};

export default config;
