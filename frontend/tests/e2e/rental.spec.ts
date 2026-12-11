import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const username=process.env.E2E_USERNAME??'lab08-browser';
const password=process.env.E2E_PASSWORD??'';
const listing='Lab 08 Drill';
async function login(page:import('@playwright/test').Page){
  await page.goto('/login');
  await page.getByLabel('Имя пользователя').fill(username);
  await page.getByLabel('Пароль').fill(password);
  await page.getByRole('button',{name:'Войти',exact:true}).click();
  await expect(page.getByRole('heading',{name:'Найти инструмент'})).toBeVisible();
}
async function search(page:import('@playwright/test').Page,start:string,end:string){
  await page.getByLabel('Начало аренды').fill(start);
  await page.getByLabel('Конец аренды').fill(end);
  await page.getByRole('button',{name:'Найти',exact:true}).click();
  await expect(page.getByRole('heading',{name:listing,exact:true})).toBeVisible();
}
test('real browser rental flow and cancellation',async({page})=>{
  await login(page);
  await search(page,'2039-01-01','2039-01-02');
  await page.getByRole('article').filter({has:page.getByRole('heading',{name:listing,exact:true})}).getByRole('button',{name:'Забронировать'}).click();
  await page.getByRole('button',{name:'Подтвердить бронирование'}).click();
  await expect(page.getByText('Бронирование создано.',{exact:false})).toBeVisible();
  await page.getByRole('navigation').getByRole('link',{name:'Мои бронирования'}).click();
  const booking=page.getByRole('article').filter({hasText:'2039-01-01'});
  await expect(booking).toHaveCount(1);
  await booking.getByLabel('Причина отмены').fill('Изменились планы');
  await booking.getByRole('button',{name:'Отменить бронирование'}).click();
  await expect(booking).toContainText('cancelled');
  await page.getByRole('button',{name:'Выйти'}).click();
  await page.goto('/bookings');
  await expect(page.getByRole('heading',{name:'Вход'})).toBeVisible();
});
test('double submit and same idempotency key yield one booking',async({page})=>{
  await login(page);
  await search(page,'2039-02-01','2039-02-02');
  await page.getByRole('article').filter({has:page.getByRole('heading',{name:listing,exact:true})}).getByRole('button',{name:'Забронировать'}).click();
  const requestPromise=page.waitForRequest(r=>r.url().endsWith('/api/bookings')&&r.method()==='POST');
  await page.getByRole('button',{name:'Подтвердить бронирование'}).evaluate((button:HTMLButtonElement)=>{button.click();button.click();});
  const first=await requestPromise;
  await expect(page.getByText('Бронирование создано.',{exact:false})).toBeVisible();
  const headers=await first.allHeaders();
  const replay=await page.request.post('/api/bookings',{data:first.postDataJSON(),headers:{Authorization:headers.authorization,'Idempotency-Key':headers['idempotency-key']}});
  expect(replay.status()).toBe(200);
  await page.getByRole('navigation').getByRole('link',{name:'Мои бронирования'}).click();
  await expect(page.getByRole('article').filter({hasText:'2039-02-01'})).toHaveCount(1);
});
test('WCAG 2.1 A/AA: login, search and booking list',async({page})=>{
  await page.goto('/login');
  await expect(page.getByRole('heading',{name:'Вход'})).toBeVisible();
  const audit=async()=>expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21a','wcag21aa']).analyze()).violations).toEqual([]);
  await audit();
  await login(page);
  await search(page,'2039-03-01','2039-03-02');
  await audit();
  await page.getByRole('navigation').getByRole('link',{name:'Мои бронирования'}).click();
  await expect(page.getByRole('heading',{name:'Мои бронирования'})).toBeVisible();
  await expect(page.getByRole('article').first()).toBeVisible();
  await audit();
});

test('broken provider contract is reported visibly',async({page})=>{
  await page.route('**/api/listings?*',async route=>{
    const response=await route.fetch();
    const body=await response.json();
    await route.fulfill({response,json:{results:body.items,limit:body.limit}});
  });
  await page.goto('/');
  await expect(page.getByRole('alert')).toContainText('Сервер прислал данные в неожиданном формате');
  await expect(page.getByText('Свободных инструментов нет.',{exact:false})).toHaveCount(0);
});
test('unknown booking status is shown read-only',async({page})=>{
  await login(page);
  await page.route('**/api/my-bookings',async route=>{
    const response=await route.fetch();
    const body=await response.json();
    if(body.items.length===0)throw new Error('Expected seeded bookings');
    await route.fulfill({response,json:{items:[{...body.items[0],status:'future_status'}]}});
  });
  await page.getByRole('navigation').getByRole('link',{name:'Мои бронирования'}).click();
  await expect(page.getByRole('article')).toContainText('future_status');
  await expect(page.getByRole('button',{name:'Отменить бронирование'})).toHaveCount(0);
});

test('consumer rejects missing listing title',async({page})=>{
  await login(page);
  await search(page,'2039-04-01','2039-04-02');
  await page.route('**/api/bookings',async route=>{
    const response=await route.fetch();
    const body=await response.json();
    delete body.listing_title;
    await route.fulfill({response,json:body});
  });
  await page.getByRole('article').filter({has:page.getByRole('heading',{name:listing,exact:true})}).getByRole('button',{name:'Забронировать'}).click();
  await page.getByRole('button',{name:'Подтвердить бронирование'}).click();
  await expect(page.getByRole('alert')).toContainText('Сервер прислал данные в неожиданном формате');
});

test('keyboard navigation reaches login controls in order',async({page})=>{
  await page.goto('/login');
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link',{name:'TutBerry'})).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link',{name:'Инструменты'})).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.getByRole('navigation').getByRole('link',{name:'Войти'})).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.getByLabel('Имя пользователя')).toBeFocused();
  await page.keyboard.type(username);
  await page.keyboard.press('Tab');
  await expect(page.getByLabel('Пароль')).toBeFocused();
  await page.keyboard.type(password);
  await page.keyboard.press('Tab');
  await expect(page.getByRole('button',{name:'Войти',exact:true})).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading',{name:'Найти инструмент'})).toBeVisible();
});
