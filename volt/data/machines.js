// 머신 8대: 차종, 이름, 번호, 색, 능력치(최고 속도, 가속, 코너링, 버티기 · 1~5)
// t 는 승률을 맞추는 미세 조정이에요 (tools/auto-race.js 로 재고 고쳐요)
// 새 차를 넣으려면 여기에 한 줄을 더하고 tools/cars/ 에서 모양을 만들어요
export const MACHINES = [
  { id: 'crimson', type: '프로토타입 레이서', t: 0.994, name: '크림슨', num: '1', color: '#E5162B', st: [5, 2, 3, 2], say: '직선에서 가장 빨라요', temper: 'plain' },
  { id: 'titan', type: '머슬카', t: 1.003, name: '타이탄', num: '8', color: '#F0761E', st: [5, 1, 2, 4], say: '느리게 출발해도 밀리지 않아요', temper: 'push' },
  { id: 'blade', type: '쐐기형 슈퍼카', name: '블레이드', num: '27', color: '#DCE1E8', st: [4, 3, 3, 2], say: '어느 코스에서나 고르게 빨라요', temper: 'plain' },
  { id: 'flash', type: '오픈 스피드스터', name: '섬광', num: '5', color: '#F5C800', st: [3, 4, 3, 2], say: '멈췄다가도 금방 속도를 내요', temper: 'plain' },
  { id: 'aurora', type: '유선형 콘셉트카', name: '오로라', num: '33', color: '#1FC9B8', st: [3, 3, 5, 1], say: '드리프트를 가장 날카롭게 해요', temper: 'drift' },
  { id: 'graphite', type: '랠리카', t: 1.012, name: '그래파이트', num: '64', color: '#C8F000', st: [3, 2, 2, 5], say: '부딪혀도 거의 흔들리지 않아요', temper: 'push' },
  { id: 'hound', type: '클래식 GT', t: 1.011, name: '하운드', num: '11', color: '#4C7DFF', st: [2, 3, 4, 3], say: '굽은 길에서 안정적이에요', temper: 'inside' },
  { id: 'bolt', type: '포뮬러', name: '번개', num: '70', color: '#FF5C9E', st: [2, 5, 4, 1], say: '출발과 부스터가 가장 빨라요', temper: 'plain' },
];
