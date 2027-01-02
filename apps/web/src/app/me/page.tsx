import { redirect } from "next/navigation";

/** 마이페이지는 홈으로 합쳤다. 저장해 둔 옛 주소로 들어와도 홈이 열린다. */
export default function MyPage() {
  redirect("/");
}
