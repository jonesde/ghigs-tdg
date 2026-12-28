import { enableAutoUnmount, mount } from "@vue/test-utils";
import { createPinia, type Pinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "@/App.vue";
import NotificationToast from "@/components/NotificationToast.vue";
import { useUiStore } from "@/stores/ui.js";

enableAutoUnmount(afterEach);

describe("NotificationToast", () => {
  let pinia: Pinia;
  let uiStore: ReturnType<typeof useUiStore>;

  beforeEach(() => {
    vi.useFakeTimers();
    pinia = createPinia();
    setActivePinia(pinia);
    uiStore = useUiStore();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  function mountToast() {
    const wrapper = mount(NotificationToast, { global: { plugins: [pinia] } });
    const shownAfter = async (milliseconds: number): Promise<string> => {
      await vi.advanceTimersByTimeAsync(milliseconds);
      return wrapper.text();
    };
    return { wrapper, shownAfter };
  }

  it("shows a notice for its duration, then hides it", async () => {
    const { shownAfter } = mountToast();
    uiStore.showNotification("Cache opened", 3000);
    expect(await shownAfter(2999)).toBe("Cache opened");
    expect(await shownAfter(1)).toBe("");
    expect(uiStore.notification).toBeNull();
  });

  it("shows a notice raised before it mounted for the time that is left", async () => {
    uiStore.showNotification("The save could not be read.", 3000);
    vi.advanceTimersByTime(2000);
    const { wrapper, shownAfter } = mountToast();
    expect(wrapper.text()).toBe("The save could not be read.");
    expect(await shownAfter(1000)).toBe("");
  });

  it("shows two notices raised together one after the other, each for its full time", async () => {
    const { shownAfter } = mountToast();
    uiStore.showNotification("First", 3000);
    uiStore.showNotification("Second", 5000);
    expect(await shownAfter(2999)).toBe("First");
    expect(await shownAfter(1)).toBe("Second");
    expect(await shownAfter(4999)).toBe("Second");
    expect(await shownAfter(1)).toBe("");
  });

  it("announces politely from a region that is present before any notice", () => {
    const { wrapper } = mountToast();
    expect(wrapper.attributes("aria-live")).toBe("polite");
    expect(wrapper.text()).toBe("");
  });

  it("is part of the app on every screen", async () => {
    const wrapper = mount(App, { global: { plugins: [pinia], stubs: { RouterView: true } } });
    uiStore.showNotification("Save failed");
    await wrapper.vm.$nextTick();
    expect(wrapper.find(".notification-toast").text()).toBe("Save failed");
  });
});
