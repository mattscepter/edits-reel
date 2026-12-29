import React from "react";
import {Composition, getInputProps, registerRoot} from "remotion";
import {Scenes} from "./Scenes";
const data = getInputProps() as any;
registerRoot(() => <Composition id="Scenes" component={Scenes} width={data.width} height={data.height} fps={data.fps} durationInFrames={Math.round(data.duration * data.fps)} />);
