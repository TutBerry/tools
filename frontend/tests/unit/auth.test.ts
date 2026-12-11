import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { hasSession, logout, refreshSession, request, saveSession } from '../../src/api/client';
const pair={access_token:'access-value',refresh_token:'refresh-value',token_type:'Bearer' as const,expires_in:900};
const response=(body:unknown,status=200)=>new Response(JSON.stringify(body),{status,headers:{'Content-Type':'application/json'}});
beforeEach(()=>{logout();vi.stubGlobal('fetch',vi.fn());});
afterEach(()=>{logout();vi.unstubAllGlobals();});
describe('auth',()=>{
  it('shares refresh across concurrent requests',async()=>{saveSession(pair);const fetchMock=vi.mocked(fetch);fetchMock.mockResolvedValue(response(pair));await Promise.all([refreshSession(),refreshSession(),refreshSession()]);expect(fetchMock).toHaveBeenCalledTimes(1);});
  it('keeps refresh token after network failure',async()=>{saveSession(pair);vi.mocked(fetch).mockRejectedValue(new Error('offline'));await expect(refreshSession()).rejects.toMatchObject({status:0});expect(hasSession()).toBe(true);});
  it('removes session on rejected refresh',async()=>{saveSession(pair);vi.mocked(fetch).mockResolvedValue(response({},401));await expect(refreshSession()).rejects.toMatchObject({status:401});expect(hasSession()).toBe(false);});
  it('retries once with the new access token',async()=>{saveSession(pair);const mock=vi.mocked(fetch);mock.mockResolvedValueOnce(response({},401)).mockResolvedValueOnce(response({...pair,access_token:'updated-access'})).mockResolvedValueOnce(response({items:[]}));await request('/my-bookings','myBookings');expect(mock).toHaveBeenCalledTimes(3);expect(mock.mock.calls[2][1]?.headers).toMatchObject({Authorization:'Bearer updated-access'});});
  it('does not loop on a second unauthorized response',async()=>{saveSession(pair);const mock=vi.mocked(fetch);mock.mockResolvedValueOnce(response({},401)).mockResolvedValueOnce(response(pair)).mockResolvedValueOnce(response({},401));await expect(request('/my-bookings','myBookings')).rejects.toMatchObject({status:401});expect(mock).toHaveBeenCalledTimes(3);});
});
