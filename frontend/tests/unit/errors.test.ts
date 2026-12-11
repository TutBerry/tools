import { describe,it,expect } from 'vitest';
import { ApiError,fieldMessage,problemMessage } from '../../src/api/errors';
describe('API problem messages',()=>{
  it('distinguishes blocked dates from other conflicts',()=>expect(problemMessage('urn:tutberry:problem:dates-blocked',409)).toBe('Выбранные даты закрыты владельцем.'));
  it('falls back to known status',()=>expect(problemMessage('unknown',400)).toBe('Проверьте введённые данные.'));
  it('does not expose raw field details',()=>expect(fieldMessage(new ApiError(400,'bad','',{reason:['internal detail']}),'reason')).toBe('Укажите причину отмены (от 1 до 500 символов).'));
  it('does not mark unrelated fields',()=>expect(fieldMessage(new ApiError(400,'bad','',{reason:['error']}),'end_date')).toBe(''));
});
