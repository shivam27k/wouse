const trackpad = document.getElementById("trackpad");
const connection = document.getElementById("connection");
const fullscreenButton = document.getElementById("fullscreenButton");
const leftClickButton = document.getElementById("leftClickButton");
const rightClickButton = document.getElementById("rightClickButton");

const TAP_MAX_DURATION_MS = 220;
const TAP_MAX_MOVE_PX = 12;
const DOUBLE_TAP_WINDOW_MS = 280;
const MOVE_SEND_INTERVAL_MS = 16;
const POINTER_SPEED = 1.65;
const SCROLL_SPEED = 480.0;
const SCROLL_SEND_INTERVAL_MS = 28;
const SCROLL_MOMENTUM_DECAY = 0.86;
const SCROLL_MOMENTUM_MIN_VELOCITY = 0.04;
const SCROLL_MOMENTUM_INTERVAL_MS = 16;

let activeTouches = new Map();
let primaryTouchId = null;
let startPoint = null;
let lastPoint = null;
let touchStartedAt = 0;
let lastSingleTapAt = 0;
let pendingSingleTap = null;
let twoFingerTapCandidate = null;
let moveAccumulator = { dx: 0, dy: 0 };
let lastMoveSentAt = 0;
let pendingMoveFlush = null;
let lastTwoFingerCenter = null;
let lastTwoFingerMoveAt = 0;
let scrollVelocity = 0;
let scrollAccumulator = 0;
let lastScrollSentAt = 0;
let pendingScrollFlush = null;
let momentumTimer = null;

function postJson(url, payload) {
  return fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    keepalive: true,
  }).then((response) => {
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    connection.textContent = "Connected";
    return response.json();
  }).catch((error) => {
    connection.textContent = "Connection issue";
    console.error(error);
  });
}

function sendClick(action) {
  pulse();
  postJson("/api/click", { action });
}

function sendButton(button, action) {
  pulse();
  postJson("/api/button", { button, action });
}

function queueMove(dx, dy) {
  moveAccumulator.dx += dx * POINTER_SPEED;
  moveAccumulator.dy += dy * POINTER_SPEED;

  const now = performance.now();
  if (now - lastMoveSentAt < MOVE_SEND_INTERVAL_MS) {
    scheduleMoveFlush();
    return;
  }

  flushMove();
}

function scheduleMoveFlush() {
  if (pendingMoveFlush !== null) {
    return;
  }

  pendingMoveFlush = setTimeout(() => {
    pendingMoveFlush = null;
    flushMove();
  }, MOVE_SEND_INTERVAL_MS);
}

function flushMove() {
  if (moveAccumulator.dx === 0 && moveAccumulator.dy === 0) {
    return;
  }

  const payload = {
    dx: moveAccumulator.dx,
    dy: moveAccumulator.dy,
  };

  moveAccumulator = { dx: 0, dy: 0 };
  lastMoveSentAt = performance.now();
  postJson("/api/move", payload);
}

function queueScroll(deltaY) {
  scrollAccumulator += -deltaY * SCROLL_SPEED;

  const now = performance.now();
  if (now - lastScrollSentAt < SCROLL_SEND_INTERVAL_MS) {
    scheduleScrollFlush();
    return;
  }

  flushScroll();
}

function scheduleScrollFlush() {
  if (pendingScrollFlush !== null) {
    return;
  }

  pendingScrollFlush = setTimeout(() => {
    pendingScrollFlush = null;
    flushScroll();
  }, SCROLL_SEND_INTERVAL_MS);
}

function flushScroll() {
  if (Math.abs(scrollAccumulator) < 1) {
    return;
  }

  const scrollSteps = Math.trunc(scrollAccumulator);
  scrollAccumulator -= scrollSteps;
  lastScrollSentAt = performance.now();
  postJson("/api/scroll", { amount: scrollSteps });
}

function stopScrollMomentum() {
  if (momentumTimer !== null) {
    clearInterval(momentumTimer);
    momentumTimer = null;
  }
}

function startScrollMomentum() {
  stopScrollMomentum();

  let velocity = scrollVelocity;
  if (Math.abs(velocity) < SCROLL_MOMENTUM_MIN_VELOCITY) {
    return;
  }

  momentumTimer = setInterval(() => {
    velocity *= SCROLL_MOMENTUM_DECAY;
    if (Math.abs(velocity) < SCROLL_MOMENTUM_MIN_VELOCITY) {
      stopScrollMomentum();
      return;
    }

    queueScroll(velocity * SCROLL_MOMENTUM_INTERVAL_MS);
  }, SCROLL_MOMENTUM_INTERVAL_MS);
}

function pulse() {
  trackpad.classList.remove("pulse");
  requestAnimationFrame(() => trackpad.classList.add("pulse"));
}

function enterFullscreen() {
  const target = document.documentElement;
  const requestFullscreen =
    target.requestFullscreen ||
    target.webkitRequestFullscreen ||
    target.msRequestFullscreen;

  if (!requestFullscreen) {
    fullscreenButton.hidden = true;
    return;
  }

  requestFullscreen.call(target).catch((error) => {
    console.error(error);
  });
}

function updateFullscreenButton() {
  const fullscreenElement =
    document.fullscreenElement ||
    document.webkitFullscreenElement ||
    document.msFullscreenElement;

  fullscreenButton.hidden = Boolean(fullscreenElement);
}

function getPoint(touch) {
  return { x: touch.clientX, y: touch.clientY };
}

function distance(a, b) {
  if (!a || !b) {
    return 0;
  }
  return Math.hypot(a.x - b.x, a.y - b.y);
}

function handleTouchStart(event) {
  if (event.target.closest("button")) {
    return;
  }

  event.preventDefault();

  for (const touch of event.changedTouches) {
    activeTouches.set(touch.identifier, getPoint(touch));
  }

  if (activeTouches.size === 2) {
    stopScrollMomentum();
    twoFingerTapCandidate = {
      startedAt: performance.now(),
      points: new Map(activeTouches),
      moved: false,
    };
    lastTwoFingerCenter = getTouchCenter();
    lastTwoFingerMoveAt = performance.now();
    scrollVelocity = 0;
  }

  if (activeTouches.size === 1 && primaryTouchId === null) {
    const touch = event.changedTouches[0];
    primaryTouchId = touch.identifier;
    startPoint = getPoint(touch);
    lastPoint = startPoint;
    touchStartedAt = performance.now();
  }
}

function handleTouchMove(event) {
  if (event.target.closest("button")) {
    return;
  }

  event.preventDefault();

  for (const touch of event.changedTouches) {
    const point = getPoint(touch);
    activeTouches.set(touch.identifier, point);

    if (twoFingerTapCandidate?.points.has(touch.identifier)) {
      const start = twoFingerTapCandidate.points.get(touch.identifier);
      if (distance(start, point) > TAP_MAX_MOVE_PX) {
        twoFingerTapCandidate.moved = true;
      }
    }

    if (touch.identifier === primaryTouchId && activeTouches.size === 1 && lastPoint) {
      const dx = point.x - lastPoint.x;
      const dy = point.y - lastPoint.y;
      lastPoint = point;
      queueMove(dx, dy);
    }
  }

  if (activeTouches.size === 2) {
    const center = getTouchCenter();
    if (center && lastTwoFingerCenter) {
      const now = performance.now();
      const deltaY = center.y - lastTwoFingerCenter.y;
      const elapsed = Math.max(1, now - lastTwoFingerMoveAt);
      scrollVelocity = deltaY / elapsed;
      lastTwoFingerMoveAt = now;
      queueScroll(deltaY);
    }
    lastTwoFingerCenter = center;
  }
}

function handleTouchEnd(event) {
  if (event.target.closest("button")) {
    return;
  }

  event.preventDefault();
  flushMove();
  flushScroll();

  const endedTouches = Array.from(event.changedTouches);
  const wasTwoFingerTap = isTwoFingerTap(endedTouches);

  if (wasTwoFingerTap) {
    clearTimeout(pendingSingleTap);
    pendingSingleTap = null;
    sendClick("right");
  } else {
    for (const touch of endedTouches) {
      if (touch.identifier === primaryTouchId) {
        const point = getPoint(touch);
        const duration = performance.now() - touchStartedAt;
        const moved = distance(startPoint, point);
        if (duration <= TAP_MAX_DURATION_MS && moved <= TAP_MAX_MOVE_PX) {
          handleSingleFingerTap();
        }
      }
    }
  }

  for (const touch of endedTouches) {
    activeTouches.delete(touch.identifier);
    if (touch.identifier === primaryTouchId) {
      primaryTouchId = null;
      startPoint = null;
      lastPoint = null;
    }
  }

  if (activeTouches.size === 0) {
    primaryTouchId = null;
    twoFingerTapCandidate = null;
    lastTwoFingerCenter = null;
    startScrollMomentum();
  }
}

function isTwoFingerTap(endedTouches) {
  if (!twoFingerTapCandidate) {
    return false;
  }

  const now = performance.now();
  const allCandidateTouchesEnded = Array.from(twoFingerTapCandidate.points.keys())
    .every((id) => endedTouches.some((touch) => touch.identifier === id) || !activeTouches.has(id));

  return (
    allCandidateTouchesEnded &&
    now - twoFingerTapCandidate.startedAt <= TAP_MAX_DURATION_MS &&
    !twoFingerTapCandidate.moved
  );
}

function handleSingleFingerTap() {
  const now = performance.now();
  if (now - lastSingleTapAt <= DOUBLE_TAP_WINDOW_MS) {
    clearTimeout(pendingSingleTap);
    pendingSingleTap = null;
    lastSingleTapAt = 0;
    sendClick("double");
    return;
  }

  lastSingleTapAt = now;
  pendingSingleTap = setTimeout(() => {
    pendingSingleTap = null;
    sendClick("left");
  }, DOUBLE_TAP_WINDOW_MS);
}

function handleTouchCancel(event) {
  if (event.target.closest("button")) {
    return;
  }

  event.preventDefault();
  flushMove();
  flushScroll();
  activeTouches.clear();
  primaryTouchId = null;
  startPoint = null;
  lastPoint = null;
  lastTwoFingerCenter = null;
  scrollVelocity = 0;
  stopScrollMomentum();
}

function getTouchCenter() {
  if (activeTouches.size === 0) {
    return null;
  }

  let x = 0;
  let y = 0;
  for (const point of activeTouches.values()) {
    x += point.x;
    y += point.y;
  }

  return {
    x: x / activeTouches.size,
    y: y / activeTouches.size,
  };
}

trackpad.addEventListener("touchstart", handleTouchStart, { passive: false });
trackpad.addEventListener("touchmove", handleTouchMove, { passive: false });
trackpad.addEventListener("touchend", handleTouchEnd, { passive: false });
trackpad.addEventListener("touchcancel", handleTouchCancel, { passive: false });
fullscreenButton.addEventListener("click", enterFullscreen);
wireMouseButton(leftClickButton, "left");
wireMouseButton(rightClickButton, "right");
document.addEventListener("fullscreenchange", updateFullscreenButton);
document.addEventListener("webkitfullscreenchange", updateFullscreenButton);
document.addEventListener("msfullscreenchange", updateFullscreenButton);

document.addEventListener("gesturestart", (event) => event.preventDefault());

function wireMouseButton(element, button) {
  let pressed = false;

  element.addEventListener("pointerdown", (event) => {
    event.preventDefault();
    element.setPointerCapture(event.pointerId);
    pressed = true;
    sendButton(button, "down");
  });

  element.addEventListener("pointerup", (event) => {
    event.preventDefault();
    if (!pressed) {
      return;
    }
    pressed = false;
    sendButton(button, "up");
  });

  element.addEventListener("pointercancel", () => {
    if (!pressed) {
      return;
    }
    pressed = false;
    sendButton(button, "up");
  });
}
