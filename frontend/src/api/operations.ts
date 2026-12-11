import { request } from './client';
import { ContractError } from './errors';
import type { Booking, BookingCreated, BookingInput, ListingList } from './types';
export function searchListings(start_date:string,end_date:string){return request<ListingList>('/listings?'+new URLSearchParams({start_date,end_date}),'searchListings',{auth:false});}
export async function createBooking(body:BookingInput,key:string){const booking=await request<BookingCreated>('/bookings','createBooking',{method:'POST',body,idempotencyKey:key});if(!booking.listing_title?.trim())throw new ContractError('createBooking:consumer listing_title');return booking;}
export function myBookings(){return request<{items:Booking[]}>('/my-bookings','myBookings');}
export function cancelBooking(id:string,reason:string){return request<Booking>('/bookings/'+encodeURIComponent(id)+'/cancellation','cancelBooking',{method:'POST',body:{reason}});}
