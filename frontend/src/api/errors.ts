export class ApiError extends Error {
  constructor(public status: number, public userMessage: string, public requestId = '', public fields: Record<string, unknown> = {}, public retryAfter = '') { super(userMessage); this.name='ApiError'; }
  get isRetryable(){return this.status===0 || this.status===429 || this.status>=500;}
}
export class ContractError extends Error {
  readonly userMessage='Сервер прислал данные в неожиданном формате. Обратитесь в поддержку.';
  readonly isRetryable=false;
  constructor(public operation: string, public requestId=''){super('Contract violation: '+operation);this.name='ContractError';}
}
export const messages: Record<number,string> = {400:'Проверьте введённые данные.',401:'Необходимо войти в аккаунт.',403:'Это действие недоступно.',404:'Объект не найден.',409:'Действие конфликтует с текущим состоянием. Проверьте даты или обновите список.',429:'Слишком много запросов. Повторите позже.'};

const problemMessages:Record<string,string>={
  'urn:tutberry:problem:invalid-idempotency-key':'Не удалось проверить повтор запроса.',
  'urn:tutberry:problem:idempotency-conflict':'Этот ключ уже использован для другой заявки.',
  'urn:tutberry:problem:listing-not-found':'Инструмент больше недоступен.',
  'urn:tutberry:problem:own-listing':'Нельзя арендовать собственный инструмент.',
  'urn:tutberry:problem:dates-blocked':'Выбранные даты закрыты владельцем.',
  'urn:tutberry:problem:dates-unavailable':'Инструмент уже занят на выбранные даты.',
  'urn:tutberry:problem:invalid-booking':'Проверьте период аренды.',
  'urn:tutberry:problem:invalid-reason':'Укажите причину отмены.',
  'urn:tutberry:problem:cannot-cancel':'Бронирование больше нельзя отменить.',
};
export function problemMessage(type:unknown,status:number){return (typeof type==='string'?problemMessages[type]:undefined)??messages[status]??'Сервер недоступен. Повторите позже.';}
export function fieldMessage(error:unknown,field:string):string {
  if(!(error instanceof ApiError)||!Object.hasOwn(error.fields,field))return '';
  const labels:Record<string,string>={reason:'Укажите причину отмены (от 1 до 500 символов).',start_date:'Проверьте дату начала аренды.',end_date:'Проверьте дату окончания аренды.',listing_id:'Выберите доступный инструмент.',username:'Проверьте имя пользователя.',password:'Проверьте пароль.'};
  return labels[field]??'Проверьте значение поля.';
}
