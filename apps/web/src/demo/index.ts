// Public entry point for the demo experience
export { DemoFrame } from "./components/DemoFrame";
export { DEMO_STEPS, useDemoStore } from "./story/useDemoStore";
export type { DemoStep } from "./story/useDemoStore";
export * as scenarios from "./scenarios";
export * as seed from "./seed";
export { mockApi, setDemoSpeed } from "./mock_api/mock_client";
