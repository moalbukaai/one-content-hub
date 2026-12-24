import React from "react";
import { AbsoluteFill, Composition, registerRoot } from "remotion";
import { brand } from "./brand.js";

// Put each video in src/reels/ and register it here. Its id must contain the video's number, for example "Reel001".
const Start = () => (
  <AbsoluteFill style={{ background: brand.background, color: brand.text, alignItems: "center", justifyContent: "center", fontFamily: "sans-serif", fontSize: 72 }}>
    {brand.name}
  </AbsoluteFill>
);

registerRoot(() => (
  <>
    <Composition id="Start" component={Start} width={1080} height={1920} fps={30} durationInFrames={90} />
  </>
));
