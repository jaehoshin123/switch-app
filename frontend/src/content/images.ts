import type { Card } from "@/domain/types";

const PROMPT = "이 장면을 영어로 설명해 보세요.";
const DRAWN = "개발용으로 직접 그린 그림";

// alt는 정답을 알려 주지 않는 중립적인 설명만 쓴다.
export const imageCards: Card[] = [
  { id: "i01", track: "image", prompt: PROMPT, topic: "이동", difficulty: 1, pattern: "장면", group: "bus",
    image: { src: "/images/bus-stop.svg", alt: "버스 정류장이 있는 거리 그림", source: DRAWN },
    answers: ["He's running to catch the bus.", "It looks like he's about to miss the bus.", "A man with a backpack is waving at the bus."] },
  { id: "i02", track: "image", prompt: PROMPT, topic: "날씨", difficulty: 1, pattern: "장면", group: "rain",
    image: { src: "/images/rainy-walk.svg", alt: "비 오는 날 공원 그림", source: DRAWN },
    answers: ["A woman is walking her dog in the rain.", "She's holding a red umbrella.", "The dog is wearing a yellow raincoat."] },
  { id: "i03", track: "image", prompt: PROMPT, topic: "일상", difficulty: 2, pattern: "장면", group: "cafe",
    image: { src: "/images/cafe.svg", alt: "창가 자리가 있는 카페 그림", source: DRAWN },
    answers: ["A man is working on his laptop at a café.", "There's a cup of coffee next to his laptop.", "It looks like it's getting dark outside."] },
  { id: "i04", track: "image", prompt: PROMPT, topic: "집", difficulty: 2, pattern: "장면", group: "moving",
    image: { src: "/images/boxes.svg", alt: "집 앞 그림", source: DRAWN },
    answers: ["Someone is carrying a tall stack of boxes.", "The top box looks like it's about to fall.", "They might be moving into a new place."] },
];
