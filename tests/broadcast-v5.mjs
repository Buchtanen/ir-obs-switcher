import assert from "node:assert/strict";
import { Broadcast, sysinfoMode } from "../src/irswitch/web/overlay/js/broadcast-model.js";

const race = {
  connected: true, session_num: 1, subsession_id: "88", overlay_mode: "RACE",
  class_name: "GT4", track_name: "Summit Point", player_name: "Morgan",
  class_position: 7, position: 11, lap: 8, total_laps: 20, car_number: "064",
  opponent_ahead: { car_idx: 17, class_position: 6, display_name: "A. Keller", gap: 0.84 },
  opponent_behind: { car_idx: 11, class_position: 8, display_name: "K. Mori", gap: 0.62 },
};
const battle = { type: "event", format: "v4", phase: "ENTER", eventType: "HUNTING",
  correlationId: "front", target: {carId: "17"}, metrics: {direction: "front"} };
const config = { driverLabel: "Buchtanen", copyCatalog: {
  "broadcast.battle": "BATTLE FOR", "broadcast.alongside": "ALONGSIDE",
  "broadcast.race": "RACE", "broadcast.lap": "LAP", "session.finish": "FINISH",
  "lap.personal_best": "PERSONAL BEST", "exception.incident": "INCIDENT",
  "position.gained": "POSITION GAINED", "timing.sector_split": "SECTOR",
  "pit.lane": "PIT LANE", "broadcast.practice": "PRACTICE",
}};
const boot = {type: "snapshot", race, v5: config, activeEvents: [battle]};
const snapshot = (...activeStories) => ({type:"STATE_SNAPSHOT", activeStories});
const update = data => ({type:"state", domain:"race", data:{...race,...data}});
const event = (eventType, metrics, token) => ({
  type:"event", format:"v4", phase:"RESULT", eventType,
  eventId: eventType, metrics, copy: {headlineToken:token},
});
const hud = new Broadcast();
const feed = (msg, now=0) => {hud.receive(msg,now);return hud.frame(now);};
assert.equal(feed(boot).ahead, null);
assert.equal(feed(snapshot(battle)).title,"BATTLE FOR P6");
let frame = hud.frame(0);
assert.deepEqual(frame.player, ["P7","BUCHTANEN","#064"]);
assert.deepEqual(frame.ahead, ["P6","A. Keller","0.84 s"]);
assert.deepEqual(frame.behind, ["P8","K. Mori","0.62 s"]);
assert.equal(frame.lap,"8 / 20");
assert.equal(feed(update({gap_ahead:0.28})).ahead[2],"0.28 s");
assert.equal(feed({...battle, eventType:"SIDE_BY_SIDE",phase:"UPDATE"}).ahead[2],"ALONGSIDE");
const best = event("PERSONAL_BEST",{lapTime:74.032},"lap.personal_best");
assert.equal(feed(best).notice,null);
assert.equal(feed({...battle,phase:"EXIT"}).ahead,null);
assert.equal(feed(snapshot()).notice,null);
assert.equal(feed({...battle, target:{carId:"92"}}).ahead,null);
assert.equal(feed(snapshot({...battle, target:{carId:"11"},metrics:{direction:"rear"},
    eventType:"HUNTED"})).title,"BATTLE FOR P7");
assert.equal(feed(update({on_pit_road:true})).ahead,null);
assert.equal(feed(update({player_in_pit_stall:true,on_pit_road:true})).player[0],"#064");
assert.equal(feed(update({data_quality:"stale"})),null);
assert.equal(feed(update({})).ahead,null);
assert.equal(feed(snapshot(battle)).title,"BATTLE FOR P6");
assert.equal(feed(update({stale_for_ms:3001})),null);
assert.equal(feed(update({stale_for_ms:0})).ahead,null);
hud.clearFeed();
assert.equal(hud.frame(0), null);
assert.equal(feed(update({})).player[1], "BUCHTANEN");
assert.equal(hud.frame(0).phase, "RACE");
assert.equal(feed(best,10).notice.value,"1:14.032");
const gain=event("POSITION_GAINED",{oldPosition:7,newPosition:6},"position.gained");
feed(update({class_position:6}),90);
assert.equal(feed(gain,100).notice.value,"P7 → P6");
assert.equal(feed(best,200).notice.value,"P7 → P6");
assert.equal(feed(snapshot(),210).notice.value,"P7 → P6");
assert.equal(hud.frame(10000).notice,null);
assert.equal(feed(event("SECTOR_SPLIT",{segmentTime:0},"timing.sector_split"),11000).notice,null);
assert.equal(feed(event("INCIDENT",{value:2},"exception.incident"),12000).notice.value,"+2x");
assert.equal(feed(update({session_num:2}),12001).notice,null);
assert.equal(feed(update({connected:false})),null);
assert.equal(feed(snapshot(battle)),null);
assert.equal(feed(update({})).title,"");
assert.equal(feed(update({class_position:null, position:0,lap:0})).lap,"");
assert.equal(feed(update({overlay_mode:"PRACTICE"})).phase,"PRACTICE");
assert.equal(feed(snapshot(battle)).ahead,null);
assert.equal(feed(update({overlay_mode:"RACE"})).ahead,null);
assert.equal(sysinfoMode(new URLSearchParams("sysinfo=off"),"full"),"off");
assert.equal(sysinfoMode(new URLSearchParams("view=sysinfo"),"off"),"full");
assert.equal(sysinfoMode(new URLSearchParams("sysinfo=compact"),"off"),"compact");
assert.equal(sysinfoMode(new URLSearchParams("sysinfo=bad"),"off"),"off");

Object.assign(config.copyCatalog, {
  "broadcast.closest_rear": "CLOSER BEHIND", "broadcast.closing":"GAP SHRINKING",
  "broadcast.earlier_best":"BEST SEEN", "broadcast.finish":"PROVISIONAL",
});
feed(boot);
const trio = {...battle,eventId:"trio1",eventType:"BATTLE_FOR_POSITION",target:null,correlationId:"duel",
  metrics:{frontTargetCarIdx:17,rearTargetCarIdx:11,runEpoch:0},
  director57:{closer_side:"behind"}};
const trioFrame = feed(trio);
assert.equal(trioFrame.ahead[1], "A. Keller");
assert.equal(trioFrame.behind[1],"K. Mori");
assert.equal(trioFrame.context,"CLOSER BEHIND");
const { director57, ...plainTrio } = trio;
assert.equal(feed(snapshot(plainTrio)).context,"CLOSER BEHIND");
assert.equal(feed(snapshot({...plainTrio,eventId:"trio2"})).context,"");
assert.equal(feed(snapshot({...trio,metrics:{...trio.metrics,runEpoch:2}})).ahead,null);
feed(trio);
assert.equal(feed(update({opponent_behind:null})).context, "");
assert.equal(feed(update({gap_ahead:0.19})).context, "");
feed(boot);
assert.equal(feed({...battle,director57:{gap_change:"closing"}}).context,"GAP SHRINKING");
assert.equal(feed(update({session_num:2})).context,"");
feed(boot);
assert.equal(feed({...trio,metrics:{...trio.metrics,runEpoch:2}}).ahead,null);
feed(boot);
const result=feed({...event("FINISH",{position:11,classPosition:7}),director57:{class_finish:7,best_observed_position:6}});
assert.equal(result.notice.value,"P7");
assert.equal(result.notice.detail, "BEST SEEN P6");
feed(boot);
feed(update({lap:14,lap_completed:13,total_laps:13,player_finished:true}));
const finish=feed({...event("FINISH",{position:11}),director57:{class_finish:7,
    best_observed_position:6,lowest_observed_position:10,recovery:"resumed_after_stop"}});
assert.equal(finish.lap,"13 / 13");
assert.equal(finish.notice.detail,"P10 → P7");
feed(boot);
assert.equal(feed(gain).notice,null);
feed(update({class_position:6}));
assert.equal(feed(gain).notice.value,"P7 → P6");
assert.equal(feed(update({class_position:8})).notice,null);
feed(boot);
feed(battle);
feed({...battle,phase:"EXIT"},100);
assert.equal(feed(update({gap_ahead:0.91}),200).ahead[2],"0.91 s");
assert.equal(hud.frame(1601).ahead,null);
feed(battle,1602);
feed({...battle,phase:"EXIT"},1603);
assert.equal(feed(update({opponent_ahead:{...race.opponent_ahead,car_idx:12}}),1700).ahead,null);
assert.equal(feed(update({}),1800).ahead,null);
feed(boot);
Object.assign(config.copyCatalog,{"broadcast.limits":"OFF TRACK","broadcast.impact":"POSSIBLE CONTACT"});
assert.equal(feed(event("INCIDENT",{branch:"off_track",value:1})).notice.title,"OFF TRACK");
assert.equal(feed(event("INCIDENT",{branch:"impact",value:2})).notice.title,"POSSIBLE CONTACT");
