// 머신 8대: 이름, 번호, 색, 능력치(최고 속도, 가속, 코너링, 버티기 · 1~5)
// t 는 승률을 맞추는 미세 조정이에요 (tools/auto-race.js 로 재고 고쳐요)
// 새 차를 넣으려면 여기에 한 줄을 더하고 assets/cars.json 에 모양을 넣어요
export const MACHINES = [
  { id: 'crimson', t: 0.996, name: '크림슨', num: '1', color: '#E5162B', st: [5, 2, 3, 2], say: '직선에서 가장 빨라요', temper: 'plain' },
  { id: 'titan', t: 1.004, name: '타이탄', num: '8', color: '#F0761E', st: [5, 1, 2, 4], say: '느리게 출발해도 밀리지 않아요', temper: 'push' },
  { id: 'blade', name: '블레이드', num: '27', color: '#DCE1E8', st: [4, 3, 3, 2], say: '어느 코스에서나 고르게 빨라요', temper: 'plain' },
  { id: 'flash', name: '섬광', num: '5', color: '#F5C800', st: [3, 4, 3, 2], say: '멈췄다가도 금방 속도를 내요', temper: 'plain' },
  { id: 'aurora', name: '오로라', num: '33', color: '#1FC9B8', st: [3, 3, 5, 1], say: '드리프트를 가장 날카롭게 해요', temper: 'drift' },
  { id: 'graphite', t: 1.005, name: '그래파이트', num: '64', color: '#C8F000', st: [3, 2, 2, 5], say: '부딪혀도 거의 흔들리지 않아요', temper: 'push' },
  { id: 'hound', t: 1.011, name: '하운드', num: '11', color: '#4C7DFF', st: [2, 3, 4, 3], say: '굽은 길에서 안정적이에요', temper: 'inside' },
  { id: 'bolt', name: '번개', num: '70', color: '#FF5C9E', st: [2, 5, 4, 1], say: '출발과 부스터가 가장 빨라요', temper: 'plain' },
];
