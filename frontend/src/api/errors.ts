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
