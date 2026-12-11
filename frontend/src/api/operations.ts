import { request } from './client';
import type { Booking, BookingCreated, BookingInput, ListingList } from './types';
export function searchListings(start_date:string,end_date:string){return request<ListingList>('/listings?'+new URLSearchParams({start_date,end_date}),'searchListings',{auth:false});}
export function createBooking(body:BookingInput,key:string){return request<BookingCreated>('/bookings','createBooking',{method:'POST',body,idempotencyKey:key});}
export function myBookings(){return request<{items:Booking[]}>('/my-bookings','myBookings');}
export function cancelBooking(id:string,reason:string){return request<Booking>('/bookings/'+encodeURIComponent(id)+'/cancellation','cancelBooking',{method:'POST',body:{reason}});}
