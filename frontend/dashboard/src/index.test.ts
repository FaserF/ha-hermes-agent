import { describe, expect, it } from "vitest";
import "./index";

describe("hermes-agent dashboard bundle", () => {
  it("registers custom elements", () => {
    expect(customElements.get("hermes-status-card")).toBeDefined();
    expect(customElements.get("hermes-prompt-feature")).toBeDefined();
  });
});
