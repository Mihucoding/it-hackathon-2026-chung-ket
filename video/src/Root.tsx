import React from "react";
import { Composition } from "remotion";
import { FPS, TONG, Video } from "./Video";

export const Root: React.FC = () => <Composition id="GioiThieu" component={Video} durationInFrames={TONG} fps={FPS} width={1920} height={1080} />;
