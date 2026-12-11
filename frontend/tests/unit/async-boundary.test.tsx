import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AsyncBoundary, ErrorNotice } from '../../src/components/AsyncBoundary';
import { ApiError, ContractError } from '../../src/api/errors';
import type { AsyncState } from '../../src/hooks/useAsyncState';

afterEach(cleanup);
function show(state: AsyncState<string[]>, retry=vi.fn()) {
  render(<AsyncBoundary state={state} isEmpty={data=>data.length===0} empty={<button>Изменить даты</button>} retry={retry}>{data=><p>{data.join(', ')}</p>}</AsyncBoundary>);
  return retry;
}
describe('AsyncBoundary',()=>{
  it('shows loading status',()=>{show({kind:'loading'});expect(screen.getByRole('status').textContent).toContain('Загрузка');});
  it('shows successful data',()=>{show({kind:'success',data:['Дрель']});expect(screen.getByText('Дрель')).toBeTruthy();});
  it('shows actionable empty state',()=>{show({kind:'success',data:[]});expect(screen.getByRole('button',{name:'Изменить даты'})).toBeTruthy();});
  it('shows error instead of empty data',()=>{show({kind:'error',error:new ApiError(503,'Сервер недоступен')});expect(screen.getByRole('alert')).toBeTruthy();expect(screen.queryByText('Изменить даты')).toBeNull();});
  it('retries network failure',()=>{const retry=show({kind:'error',error:new ApiError(0,'Нет связи')});fireEvent.click(screen.getByRole('button',{name:'Повторить'}));expect(retry).toHaveBeenCalledOnce();});
  it('does not retry validation error',()=>{show({kind:'error',error:new ApiError(400,'Проверьте данные')});expect(screen.queryByRole('button',{name:'Повторить'})).toBeNull();});
  it('does not retry broken contract',()=>{show({kind:'error',error:new ContractError('searchListings')});expect(screen.queryByRole('button',{name:'Повторить'})).toBeNull();});
  it('displays request ID',()=>{show({kind:'error',error:new ApiError(500,'Ошибка','request-test-123')});expect(screen.getByText('request-test-123')).toBeTruthy();});
  it('displays retry-after',()=>{render(<ErrorNotice error={new ApiError(429,'Лимит','',{},'30')}/>);expect(screen.getByText('Повтор через 30 с')).toBeTruthy();});
  it('does not render a raw exception',()=>{render(<ErrorNotice error={new Error('internal stack trace')}/>);expect(screen.queryByText('internal stack trace')).toBeNull();expect(screen.getByRole('alert')).toBeTruthy();});
  it('does not show stale results during loading',()=>{show({kind:'loading'});expect(screen.queryByText('Дрель')).toBeNull();});
  it('renders contract error with correlation ID',()=>{render(<ErrorNotice error={new ContractError('booking','trace-id')}/>);expect(screen.getByText('trace-id')).toBeTruthy();});
  it('does not display retry without an action',()=>{render(<ErrorNotice error={new ApiError(503,'Ошибка')}/>);expect(screen.queryByRole('button')).toBeNull();});
  it('shows no content in idle state',()=>{show({kind:'idle'});expect(screen.queryByRole('status')).toBeNull();expect(screen.queryByRole('alert')).toBeNull();});
  it('renders untrusted text as text',()=>{show({kind:'success',data:['<script>test</script>']});expect(screen.getByText('<script>test</script>')).toBeTruthy();expect(document.querySelector('script')).toBeNull();});
});
