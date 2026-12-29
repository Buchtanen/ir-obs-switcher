const BACKOFF = [1000, 2000, 5000, 10000];

function wsUrl() {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${location.host}/ws/overlay`;
}

export function openOverlaySocket(onMessage, onDisconnect) {
  let attempt = 0;
  let socket;

  function connect() {
    socket = new WebSocket(wsUrl());
    socket.onopen = () => {
      attempt = 0;
    };
    socket.onmessage = (ev) => {
      try {
        onMessage(JSON.parse(ev.data));
      } catch (err) {
        // ignore malformed
      }
    };
    socket.onclose = () => {
      onDisconnect();
      const wait = BACKOFF[Math.min(attempt, BACKOFF.length - 1)];
      attempt += 1;
      setTimeout(connect, wait);
    };
    socket.onerror = () => {
      socket.close();
    };
  }
  connect();
}
