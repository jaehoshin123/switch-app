import type { Card, Sense } from "@/domain/types";

// 직접 작성한 예시. 빈도 근거를 아직 확인하지 않아 순위를 표시하지 않는다. 사람 검수 전이다.
export const senses: Sense[] = [
  { id: "pick-up-1", verb: "pick up", meaning: "데리러 가다", usage: "사람을 차로 태우러 갈 때", separable: true, examples: [
    { en: "I'll pick you up at seven.", ko: "7시에 데리러 갈게." },
    { en: "Can you pick me up?", ko: "나 좀 데리러 와 줄래?" } ] },
  { id: "pick-up-2", verb: "pick up", meaning: "집어 들다", usage: "바닥이나 탁자에 있는 물건을 들 때", separable: true, examples: [
    { en: "She picked up her bag and left.", ko: "그녀는 가방을 집어 들고 나갔어." },
    { en: "Could you pick that up for me?", ko: "그것 좀 주워 줄래?" } ] },
  { id: "pick-up-3", verb: "pick up", meaning: "(자연스럽게) 익히다", usage: "따로 공부하지 않고 배우게 될 때", separable: true, examples: [
    { en: "I picked up some Spanish in Mexico.", ko: "멕시코에서 스페인어를 조금 익혔어." },
    { en: "Kids pick things up so fast.", ko: "아이들은 뭐든 정말 빨리 배워." } ] },
  { id: "put-off-1", verb: "put off", meaning: "미루다", usage: "할 일이나 약속을 뒤로 늦출 때", separable: true, examples: [
    { en: "I keep putting off going to the dentist.", ko: "치과 가는 걸 계속 미루고 있어." },
    { en: "Let's put it off until next week.", ko: "그건 다음 주로 미루자." } ] },
  { id: "come-up-1", verb: "come up", meaning: "(일이) 갑자기 생기다", usage: "예상 못 한 일로 계획이 바뀔 때", separable: false, examples: [
    { en: "Something came up at work.", ko: "회사에 갑자기 일이 생겼어." },
    { en: "I'll call you if anything comes up.", ko: "무슨 일 생기면 전화할게." } ] },
  { id: "figure-out-1", verb: "figure out", meaning: "알아내다", usage: "생각해서 답이나 방법을 찾을 때", separable: true, examples: [
    { en: "I can't figure out how to use this.", ko: "이거 어떻게 쓰는지 모르겠어." },
    { en: "We'll figure it out.", ko: "우리가 방법을 찾을 거야." } ] },
  { id: "run-into-1", verb: "run into", meaning: "우연히 마주치다", usage: "약속 없이 아는 사람을 만날 때", separable: false, examples: [
    { en: "I ran into my teacher at the mall.", ko: "쇼핑몰에서 선생님을 우연히 만났어." },
    { en: "We keep running into each other.", ko: "우리 자꾸 마주치네." } ] },
  { id: "run-out-of-1", verb: "run out of", meaning: "다 떨어지다", usage: "물건이나 시간이 바닥났을 때", separable: false, examples: [
    { en: "We ran out of coffee.", ko: "커피가 다 떨어졌어." },
    { en: "We're running out of time.", ko: "시간이 얼마 안 남았어." } ] },
  { id: "turn-down-1", verb: "turn down", meaning: "거절하다", usage: "제안이나 초대를 받아들이지 않을 때", separable: true, examples: [
    { en: "She turned down the job offer.", ko: "그녀는 일자리 제안을 거절했어." },
    { en: "I asked, but he turned me down.", ko: "물어봤는데 그가 거절했어." } ] },
  { id: "turn-down-2", verb: "turn down", meaning: "(소리·온도를) 줄이다", usage: "음량이나 난방을 낮출 때", separable: true, examples: [
    { en: "Can you turn the music down?", ko: "음악 소리 좀 줄여 줄래?" },
    { en: "I turned down the heat.", ko: "난방 온도를 낮췄어." } ] },
  { id: "get-over-1", verb: "get over", meaning: "극복하다, 털어내다", usage: "병이나 힘든 감정에서 벗어날 때", separable: false, examples: [
    { en: "I'm still getting over a cold.", ko: "아직 감기가 다 안 나았어." },
    { en: "It took me months to get over it.", ko: "털어내는 데 몇 달이 걸렸어." } ] },
  { id: "look-forward-to-1", verb: "look forward to", meaning: "기대하다", usage: "앞으로 있을 일이 기다려질 때. 뒤에는 명사나 -ing", separable: false, examples: [
    { en: "I'm looking forward to the weekend.", ko: "주말이 기다려져." },
    { en: "I look forward to meeting you.", ko: "만나 뵙기를 기대합니다." } ] },
];

type Row = [id: string, senseId: string, ko: string, answers: string[], form: string, difficulty: 1 | 2 | 3, topic: string];

const rows: Row[] = [
  ["e01", "put-off-1", "갑자기 일이 생겨서 약속을 미뤘어.", ["Something came up, so I put off our plans.", "Something came up, so I had to postpone our plans."], "과거형 put off + 목적어", 2, "인간관계"],
  ["e02", "pick-up-1", "공항으로 나 데리러 올 수 있어?", ["Can you pick me up at the airport?", "Could you come get me at the airport?"], "pick + 사람 + up", 1, "여행"],
  ["e03", "pick-up-1", "내가 퇴근하고 애들 데리러 갈게.", ["I'll pick up the kids after work.", "I'll go get the kids after work."], "will + pick up + 목적어", 1, "일상"],
  ["e04", "pick-up-2", "바닥에 있는 쓰레기 좀 주워 줘.", ["Please pick up the trash on the floor.", "Can you pick up that trash on the floor?"], "원형 pick up + 목적어", 1, "요청"],
  ["e05", "pick-up-3", "영화 보면서 그 표현을 익혔어.", ["I picked up that expression from watching movies.", "I learned that expression from movies."], "과거형 picked up + 목적어", 2, "습관·경험"],
  ["e06", "put-off-1", "그만 미루고 그냥 해.", ["Stop putting it off and just do it.", "Quit putting it off and get it done."], "putting + it + off", 2, "의견"],
  ["e07", "come-up-1", "미안, 급한 일이 생겨서 못 갈 것 같아.", ["Sorry, something came up, so I can't make it.", "Sorry, something urgent came up. I don't think I can go."], "과거형 came up", 2, "돌발 상황"],
  ["e08", "figure-out-1", "뭐가 문제인지 드디어 알아냈어.", ["I finally figured out what the problem was.", "I finally found out what was wrong."], "과거형 figured out + 의문사절", 2, "직장"],
  ["e09", "run-into-1", "어제 지하철에서 옛 친구를 우연히 만났어.", ["I ran into an old friend on the subway yesterday.", "I bumped into an old friend on the subway yesterday."], "과거형 ran into + 사람", 1, "인간관계"],
  ["e10", "run-out-of-1", "휴지가 다 떨어졌네.", ["We ran out of toilet paper.", "We're out of toilet paper."], "과거형 ran out of + 명사", 1, "일상"],
  ["e11", "turn-down-1", "그렇게 좋은 기회를 왜 거절했어?", ["Why did you turn down such a great opportunity?", "Why did you say no to such a great opportunity?"], "did + turn down + 목적어", 2, "직장"],
  ["e12", "turn-down-2", "텔레비전 소리 좀 줄여 줄래?", ["Can you turn down the TV?", "Could you turn the TV down a little?"], "turn down + 목적어 / turn + 목적어 + down", 1, "요청"],
  ["e13", "get-over-1", "그 일을 털어내는 데 시간이 좀 걸렸어.", ["It took me a while to get over it.", "I needed some time to get over it."], "to get over + it (붙여 씀)", 2, "감정"],
  ["e14", "look-forward-to-1", "다음 달 여행이 정말 기대돼.", ["I'm really looking forward to my trip next month.", "I can't wait for my trip next month."], "현재진행 looking forward to + 명사", 1, "여행"],
];

export const examCards: Card[] = rows.map(([id, senseId, prompt, answers, form, difficulty, topic]) => ({
  id, track: "exam", senseId, prompt, answers, form, difficulty, topic, pattern: "구동사", group: senseId,
}));
