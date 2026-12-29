/** Broadcast V5. Consume the overlay stream only. No speech or model dependency. */
import { fmtDelta, fmtGap, fmtLapTime } from "./timing-format.js?v=1.2.25";

const battles = new Set([
  "HUNTING", "HUNTED", "APPROACH", "ATTACK_RANGE", "SIDE_BY_SIDE",
  "BATTLE_FOR_POSITION", "RIVAL_THREAT",
]);
const modes = new Set(["off", "compact", "full"]);
const positive = value => Number.isFinite(value) && value > 0;
const place = value => Number.isInteger(value) && value > 0 ? "P" + value : "";
const key = event => event.correlationId || event.storyKey || event.eventId || event.eventType;
const identity = race => [race.subsession_id, race.session_num, race.run_epoch, race.overlay_mode].join("/");
const live = race => race?.connected === true && race.data_quality !== "stale"
  && !(race.stale_for_ms > 3000);

export function sysinfoMode(params, configured) {
  if (params.get("view") === "sysinfo") return "full";
  const override = params.get("sysinfo");
  if (modes.has(override)) return override;
  return modes.has(configured) ? configured : "off";
}

// A gap belongs to a specific pair. Do not transfer a stale attack to a new neighbour.
function opponent(race, stories, side, axis, copy) {
  const car = race["opponent_" + side];
  if (!car || car.car_idx == null || !car.display_name) return null;
  const front = side === "ahead";
  const match = stories.find(event => {
    if (event.eventType === "BATTLE_FOR_POSITION") {
      const target = event.metrics?.[front ? "frontTargetCarIdx" : "rearTargetCarIdx"];
      return target != null && String(target) === String(car.car_idx);
    }
    const target = event.metrics?.targetCarIdx ?? event.target?.carId;
    const direction = event.metrics?.direction;
    return battles.has(event.eventType) && String(target) === String(car.car_idx)
      && (!direction || direction === (front ? "front" : "rear"));
  });
  const gap = race["gap_" + side] ?? car.gap;
  const alongside = match?.eventType === "SIDE_BY_SIDE";
  if (!alongside && (!Number.isFinite(gap) || gap < 0 || (!match && gap > 2.5))) return null;
  const rank = car[axis];
  if (!place(rank) || !place(race[axis]) ||
      (front ? rank >= race[axis] : rank <= race[axis])) return null;
  return {
    active: Boolean(match),
    match, gap,
    row: [place(rank), car.display_name, alongside ? copy["broadcast.alongside"] : fmtGap(gap)],
  };
}

function battleContext(front, rear, copy) {
  const trio = front?.match;
  if (trio && trio === rear?.match && trio.director57?.closer_side) {
    const side = trio.director57.closer_side;
    if (side === "behind" && rear.gap < front.gap) return copy["broadcast.closest_rear"] || "";
    if (side === "ahead" && front.gap < rear.gap) return copy["broadcast.closest_front"] || "";
    return "";
  }
  const info = (front?.match || rear?.match)?.director57;
  if (info?.duel_turn) return copy["broadcast.reversed"] || "";
  if (info?.gap_change === "closing" || info?.gap_change === "opening") {
    return copy["broadcast." + info.gap_change] || "";
  }
  return "";
}

function timing(event, copy) {
  const m = event.metrics || {};
  const type = event.eventType;
  const sector = ["SECTOR_SPLIT", "SECTOR_BEST", "GAIN_FOUND", "TIME_LOST"].includes(type);
  const projected = type === "PROJECTED_LAP" || type === "POSITION_ATTACK";
  const time = sector ? m.segmentTime : projected ? m.projectedTime : m.lapTime;
  if (!positive(time)) return null;
  const best = type === "PERSONAL_BEST" || type === "SECTOR_BEST";
  const delta = sector ? m.delta : m.deltaToBest;
  const title = projected ? copy["broadcast.projected"]
    : copy[event.copy?.headlineToken] || copy[sector ? "timing.sector_split" : "lap.complete"];
  const mark = sector ? (m.timingPointId || m.sector || "") : "";
  return {
    title: [title, mark].filter(Boolean).join(" · "),
    value: fmtLapTime(time),
    detail: Number.isFinite(delta) ? fmtDelta(delta) + " s" : "",
    tone: best || projected ? "purple" : delta < 0 ? "green" : "white",
    rank: best ? 3 : 2,
  };
}

// A single, bounded result slot. Suppressed notices are discarded permanently.
function noticeFor(event, copy) {
  const m = event.metrics || {};
  const title = copy[event.copy?.headlineToken];
  switch (event.eventType) {
    case "FINISH": {
      const position = event.director57?.class_finish ?? m.position;
      if (event.director57 && place(position)) {
        const best = event.director57.best_observed_position;
        const low = event.director57.lowest_observed_position;
        const detail = event.director57.recovery && place(low) && low > position
          ? place(low) + " → " + place(position)
          : place(best) && best < position && copy["broadcast.earlier_best"]
          ? copy["broadcast.earlier_best"] + " " + place(best) : "";
        return { title: copy["session.finish"], value: place(position), detail, rank: 10 };
      }
      return { title: copy["session.finish"], value: copy["broadcast.finish"], rank: 10 };
    }
    case "INCIDENT": {
      const diagnosis = m.branch === "impact" ? copy["broadcast.impact"]
        : m.branch === "off_track" ? copy["broadcast.limits"] : "";
      return { title: diagnosis || copy["exception.incident"], value: positive(m.value) ? "+" + m.value + "x" : "",
        tone: "yellow", rank: 9 };
    }
    case "INVALID_LAP":
      return { title: copy["exception.invalid_lap"], value: "", tone: "yellow", rank: 8 };
    case "POSITION_GAINED":
    case "POSITION_LOST":
    case "OVERTAKE":
    case "BATTLE_WON": {
      if (!place(m.oldPosition) || !place(m.newPosition)) return null;
      const delta = m.oldPosition - m.newPosition;
      if (!delta) return null;
      return {
        title: copy[delta > 0 ? "position.gained" : "position.lost"],
        value: place(m.oldPosition) + " → " + place(m.newPosition),
        position: m.newPosition,
        detail: (delta > 0 ? "+" : "") + delta,
        tone: delta > 0 ? "green" : "red", rank: 7,
      };
    }
    case "PIT_ENTRY":
    case "PIT_LANE":
    case "PIT_STOPPED":
    case "PIT_RELEASED":
    case "PIT_EXIT":
    case "PIT_OUTCOME":
      if (positive(m.pitDurationProxy)) {
        return { title: copy["broadcast.pit_time"], value: m.pitDurationProxy.toFixed(1) + " s", rank: 6 };
      }
      return { title, value: place(m.exitPosition ?? m.entryPosition ?? m.position), rank: 6 };
    case "FINAL_LAP":
      return { title: copy["session.final_lap"], value: "", rank: 5 };
    case "LEADER_CHANGE":
      return { title, value: event.target?.displayName || "", rank: 4 };
    case "LAP_COMPLETE":
    case "PERSONAL_BEST":
    case "PROJECTED_LAP":
    case "POSITION_ATTACK":
    case "GAIN_FOUND":
    case "TIME_LOST":
    case "SECTOR_BEST":
    case "SECTOR_SPLIT":
      return timing(event, copy);
    default:
      return null;
  }
}

export class Broadcast {
  constructor() {
    this.config = {};
    this.active = new Map();
    this.clearFeed();
  }

  clearFeed() {
    this.system = {};
    this.bio = {};
    this.race = {};
    this.active.clear();
    this.notice = null;
    this.linger = null;
  }

  receive(msg, now) {
    if (msg.type === "snapshot") {
      this.linger = null;
      this.config = msg.v5 || {};
      this.race = msg.race || {};
      this.system = msg.system || {};
      this.bio = msg.bio || {};
      this.active.clear();
      this.notice = null;
      return;
    }
    if (msg.type === "state") {
      if (msg.domain === "system" || msg.domain === "bio") this[msg.domain] = msg.data || {};
      if (msg.domain === "race") {
        const next = msg.data || {};
        if (!live(next) || identity(next) !== identity(this.race)) {
          this.linger = null;
          this.active.clear();
          this.notice = null;
        }
        this.race = next;
      }
      return;
    }
    if (!live(this.race)) return;
    if (msg.type === "STATE_SNAPSHOT") {
      this.linger = null;
      const previous = this.active;
      this.active = new Map();
      for (const story of msg.activeStories || []) {
        if (battles.has(story?.eventType) && !["EXIT", "RESULT"].includes(story.phase)) {
          if (story.metrics?.runEpoch != null && story.metrics.runEpoch !== (this.race.run_epoch ?? 0)) continue;
          const prior = previous.get(key(story));
          // A HUD snapshot can re-publish the same event without its optional projection.
          const reuse = !story.director57 && prior?.director57 && story.eventId &&
            story.eventId === prior.eventId && story.sessionId === prior.sessionId &&
            story.eventType === prior.eventType;
          this.active.set(key(story), reuse ? {...story, director57: prior.director57} : story);
        }
      }
      return;
    }
    if (msg.type !== "event" || msg.format !== "v4") return;
    if (msg.metrics?.runEpoch != null && msg.metrics.runEpoch !== (this.race.run_epoch ?? 0)) return;
    const id = key(msg);
    if (msg.phase === "EXIT") {
      const ended = this.active.get(id);
      if (ended && ended.eventType !== "SIDE_BY_SIDE") {
        // Briefly keep the same nearby car, with a fresh gap and no stale trend.
        this.linger = { story: {...ended, director57: null}, until: now + 1500,
          rank: this.race.class_position || this.race.position };
      }
      this.active.delete(id);
      if (this.notice?.id === id) this.notice = null;
      return;
    }
    if (battles.has(msg.eventType)) {
      this.linger = null;
      if (msg.phase !== "RESULT") this.active.set(id, msg);
      return;
    }
    const candidate = noticeFor(msg, this.config.copyCatalog || {});
    if (!candidate?.title) return;
    if (candidate.position && candidate.position !== (this.race.class_position || this.race.position)) return;
    const prior = this.notice;
    if (prior && prior.until > now) {
      if (prior.rank > candidate.rank) return;
      if (prior.value === candidate.value && prior.title === candidate.title) return;
    }
    const min = msg.director57 ? (msg.eventType === "FINISH" ? 8000 : 4500) : 1000;
    const hold = Math.min(8000, Math.max(min, msg.presentation?.minHoldMs || 4500));
    this.notice = { ...candidate, id, until: now + hold };
  }

  frame(now) {
    const r = this.race;
    if (!live(r)) return null;
    const copy = this.config.copyCatalog || {};
    const racing = r.overlay_mode === "RACE";
    const finished = r.player_finished || r.session_finished;
    const pit = r.on_pit_road || r.player_in_pit_stall;
    const axis = place(r.class_position) ? "class_position" : "position";
    const rank = place(r[axis]);
    const number = r.car_number ? "#" + r.car_number : "";
    const name = this.config.driverLabel || r.player_name || copy["broadcast.driver"] || "";
    const showRank = rank && !r.player_in_pit_stall;
    const player = [showRank ? rank : number, name.toUpperCase(), showRank ? number : (r.class_name || "")];
    const mode = r.session_type === "Warmup" ? "warmup" : (r.overlay_mode || "GENERIC").toLowerCase();
    const phase = copy["broadcast." + (finished ? "results" : mode)] || copy["broadcast.generic"];
    const lapNumber = finished && positive(r.lap_completed) ? r.lap_completed : r.lap;
    const lap = racing && positive(lapNumber)
      ? lapNumber + (positive(r.total_laps) && r.total_laps >= lapNumber ? " / " + r.total_laps : "") : "";
    if (this.linger && (now >= this.linger.until || this.linger.rank !== r[axis] ||
        pit || finished || r.flag_yellow || r.mute_field)) this.linger = null;
    let title = "", context = "", ahead = null, behind = null;
    if (finished) title = copy["session.finish"];
    else if (pit) title = copy[r.player_in_pit_stall ? "pit.stopped" : "pit.lane"];
    else if (r.flag_yellow) title = copy["broadcast.caution"];
    else if (racing && !r.mute_field && (this.active.size || this.linger)) {
      const stories = [...this.active.values()].sort((a,b) =>
        Number(b.eventType === "BATTLE_FOR_POSITION") - Number(a.eventType === "BATTLE_FOR_POSITION"));
      const holding = !stories.length && this.linger;
      if (holding) stories.push(holding.story);
      const row = side => {
        const car = opponent(r, stories, side, axis, copy);
        return holding && car?.gap > 2.5 ? null : car;
      };
      const front = row("ahead");
      const rear = row("behind");
      if (front?.active || rear?.active) {
        title = copy["broadcast.battle"] + " " + (front?.active ? front.row[0] : rank);
        ahead = front?.row || null;
        behind = rear?.row || null;
        context = battleContext(front, rear, copy);
      } else this.linger = null;
    }
    if (!title && r.is_final_lap && racing) title = copy["session.final_lap"];
    if (this.notice && (this.notice.until <= now ||
        (this.notice.position && this.notice.position !== r[axis]) ||
        (this.notice.rank < 5 && (ahead || behind || pit || r.flag_yellow)) ||
        (finished && this.notice.rank < 10))) this.notice = null;
    return { player, title, context, ahead, behind, lap, phase, notice: this.notice };
  }
}
