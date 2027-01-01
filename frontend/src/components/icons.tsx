const PATHS = {
  swap: "M4 8h15m-4-4 4 4-4 4M20 16H5m4-4-4 4 4 4",
  book: "M12 6.5C10 5 7 4.5 3 4.8v13.4c4-.3 7 .2 9 1.8 2-1.600 5-2.100 9-1.800V4.800c-4-.3-7 .2-9 1.700Zm0 0V20",
  image: "M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Zm3.500 3.500a1.500 1.500 0 1 0 0 3 1.500 1.500 0 0 0 0-3ZM3.500 18l6-5.500 3 2.500 4-4.500 4.500 5",
  sliders: "M4 7h9m4 0h3M4 17h3m4 0h9M15 4.500a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5ZM9 14.500a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5Z",
  star: "m12 3.500 2.600 5.400 5.900.8-4.300 4.100 1 5.900-5.200-2.800-5.200 2.800 1-5.900-4.300-4.100 5.900-.8Z",
  prev: "m14.500 5-7 7 7 7",
  next: "m9.500 5 7 7-7 7",
  close: "M6 6l12 12M18 6 6 18",
};

export function Icon({ name, filled = false }: { name: keyof typeof PATHS; filled?: boolean }) {
  return (
    <svg className="icon" viewBox="0 0 24 24" aria-hidden="true" fill={filled ? "currentColor" : "none"}>
      <path d={PATHS[name]} />
    </svg>
  );
}
