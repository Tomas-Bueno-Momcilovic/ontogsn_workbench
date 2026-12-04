export function createEventBus() {
  const target = new EventTarget();

  function on(type, handler, options) {
    target.addEventListener(type, handler, options);
    return () => target.removeEventListener(type, handler, options);
  }

  function off(type, handler, options) {
    target.removeEventListener(type, handler, options);
  }

  function emit(type, detail) {
    target.dispatchEvent(new CustomEvent(type, { detail }));
  }

  function once(type, handler) {
    const offFn = on(type, (e) => {
      offFn();
      handler(e);
    });
    return offFn;
  }

  return { on, off, once, emit, _target: target };
}

export const bus = createEventBus();
