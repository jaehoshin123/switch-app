import type { Card } from "@/domain/types";

type Row = [id: string, ko: string, answers: string[], topic: string, difficulty: 1 | 2 | 3, pattern: string, group: string];

// 직접 작성한 예시 문장. 사람 검수 전이다.
const rows: Row[] = [
  ["s01", "막상 해보니까 별거 아니더라.", ["It wasn't that hard once I actually tried it.", "It turned out to be no big deal."], "일상", 2, "경험", "turned-out"],
  ["s02", "깜빡하고 지갑을 두고 왔어.", ["I forgot my wallet.", "I left my wallet at home."], "일상", 1, "경험", "forget"],
  ["s03", "요즘 잠을 통 못 자.", ["I haven't been sleeping well lately.", "I can't seem to get any sleep these days."], "일상", 2, "상태", "lately"],
  ["s04", "집에 가는 길에 우유 좀 사 올래?", ["Can you grab some milk on your way home?", "Could you pick up some milk on the way home?"], "일상", 1, "요청", "errand"],
  ["s05", "오늘은 그냥 집에서 쉬고 싶어.", ["I just want to stay home and relax today.", "I feel like taking it easy at home today."], "일상", 1, "의향", "feel-like"],
  ["s06", "우리 얼마 만에 보는 거지?", ["How long has it been?", "When was the last time we saw each other?"], "인간관계", 1, "질문", "long-time"],
  ["s07", "그 친구랑은 금방 친해졌어.", ["We hit it off right away.", "We became friends really quickly."], "인간관계", 2, "경험", "get-along"],
  ["s08", "내가 말이 좀 심했던 것 같아. 미안해.", ["I think I went too far. I'm sorry.", "I shouldn't have said that. I'm sorry."], "인간관계", 2, "사과", "apology"],
  ["s09", "걔는 원래 연락을 잘 안 해.", ["He's just not good at keeping in touch.", "She's never been great at staying in touch."], "인간관계", 2, "상태", "contact"],
  ["s10", "생각할수록 화가 나네.", ["The more I think about it, the angrier I get.", "It makes me madder the more I think about it."], "감정", 2, "비교", "the-more"],
  ["s11", "괜히 걱정했네.", ["I was worried for nothing.", "I guess I didn't need to worry."], "감정", 2, "경험", "worry"],
  ["s12", "너무 긴장돼서 아무 생각도 안 나.", ["I'm so nervous I can't think straight.", "I'm so nervous that my mind's gone blank."], "감정", 2, "이유·결과", "nervous"],
  ["s13", "솔직히 좀 서운했어.", ["Honestly, I was a little hurt.", "To be honest, it kind of hurt my feelings."], "감정", 3, "경험", "hurt"],
  ["s14", "이거 언제까지 드리면 될까요?", ["When do you need this by?", "When would you like me to get this to you?"], "직장", 1, "질문", "deadline"],
  ["s15", "회의가 생각보다 길어졌어요.", ["The meeting ran longer than I expected.", "The meeting went longer than expected."], "직장", 2, "비교", "meeting"],
  ["s16", "제가 확인해 보고 다시 말씀드릴게요.", ["Let me check and get back to you.", "I'll look into it and let you know."], "직장", 2, "의향", "get-back"],
  ["s17", "그 일은 제가 맡을게요.", ["I'll take care of that.", "I can handle that."], "직장", 1, "의향", "handle"],
  ["s18", "일이 산더미처럼 쌓여 있어.", ["I've got a ton of work to do.", "I'm swamped with work."], "직장", 2, "상태", "busy"],
  ["s19", "내 생각엔 굳이 그럴 필요 없을 것 같아.", ["I don't think we really need to do that.", "I don't think that's necessary."], "의견", 2, "추측", "necessary"],
  ["s20", "그건 상황에 따라 달라.", ["It depends on the situation.", "That depends."], "의견", 1, "상태", "depends"],
  ["s21", "나라면 그냥 솔직하게 말할 거야.", ["If I were you, I'd just be honest.", "I'd just tell the truth if I were you."], "의견", 2, "가정", "if-i-were"],
  ["s22", "창문 좀 닫아도 될까요?", ["Do you mind if I close the window?", "Is it okay if I close the window?"], "요청", 1, "요청", "mind-if"],
  ["s23", "조금만 천천히 말씀해 주시겠어요?", ["Could you speak a little more slowly, please?", "Would you mind slowing down a bit?"], "요청", 1, "요청", "slow-down"],
  ["s24", "체크인 전에 짐을 맡길 수 있을까요?", ["Can I leave my bags here before check-in?", "Could you hold my luggage until check-in?"], "여행", 2, "요청", "luggage"],
  ["s25", "여기서 걸어갈 만한 거리인가요?", ["Is it within walking distance?", "Can I walk there from here?"], "여행", 1, "질문", "distance"],
  ["s26", "하마터면 비행기를 놓칠 뻔했어.", ["I almost missed my flight.", "I came close to missing my flight."], "여행", 2, "경험", "almost"],
  ["s27", "휴대폰 배터리가 거의 다 됐어.", ["My phone is about to die.", "My phone's almost dead."], "돌발 상황", 1, "상태", "about-to"],
  ["s28", "차가 막혀서 좀 늦을 것 같아.", ["I'm stuck in traffic, so I'll be a little late.", "I might be a bit late because of traffic."], "돌발 상황", 1, "이유·결과", "late"],
  ["s29", "예전에는 매일 아침 뛰었어.", ["I used to run every morning.", "I used to go running every morning."], "습관·경험", 1, "경험", "used-to"],
  ["s30", "매운 음식은 아직도 적응이 안 돼.", ["I'm still not used to spicy food.", "I still can't get used to spicy food."], "습관·경험", 2, "상태", "used-to"],
];

export const sentenceCards: Card[] = rows.map(([id, prompt, answers, topic, difficulty, pattern, group]) => ({
  id, track: "sentence", prompt, answers, topic, difficulty, pattern, group,
}));
