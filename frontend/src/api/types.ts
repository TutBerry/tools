export interface Listing { id: string; title: string; category: string; location: string; daily_rate: string; deposit: string }
export interface ListingList { items: Listing[]; limit: number }
export interface BookingCreated { id: string; status: string; rent: string; deposit: string; total: string; listing_title?: string }
export interface Booking extends BookingCreated { listing_id: string; listing_title: string; start_date: string; end_date: string }
export interface TokenPair { access_token: string; refresh_token: string; token_type: 'Bearer'; expires_in: number }
export interface BookingInput { listing_id: string; start_date: string; end_date: string }
