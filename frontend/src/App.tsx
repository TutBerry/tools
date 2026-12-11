import { useEffect,useRef,useState,useSyncExternalStore } from 'react';
import type { FormEvent } from 'react';
import { Link,Navigate,Route,Routes,useNavigate } from 'react-router-dom';
import { hasSession,login,logout,subscribeAuth } from './api/client';
import { searchListings,createBooking,myBookings,cancelBooking } from './api/operations';
import type { Booking,BookingCreated,ListingList,Listing } from './api/types';
import { AsyncBoundary,ErrorNotice } from './components/AsyncBoundary';
import { fieldMessage } from './api/errors';
import { useAsyncState } from './hooks/useAsyncState';
function today(){const d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');}
function useAuth(){return useSyncExternalStore(subscribeAuth,hasSession);}
function Login(){
  const navigate=useNavigate(),[username,setUsername]=useState(''),[password,setPassword]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState<unknown>(null);
  async function submit(e:FormEvent){e.preventDefault();if(busy)return;setBusy(true);setError(null);try{await login(username,password);navigate('/');}catch(e){setError(e);}finally{setBusy(false);}}
  return <section><h1>Вход</h1><form onSubmit={submit}><label>Имя пользователя<input required autoComplete="username" value={username} onChange={e=>setUsername(e.target.value)}/></label><label>Пароль<input required type="password" autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)}/></label><button disabled={busy}>{busy?'Вход…':'Войти'}</button></form>{error!==null&&<ErrorNotice error={error}/>}</section>;
}
function BookForm({listing,start,end,onClose}:{listing:Listing;start:string;end:string;onClose:()=>void}){
  const key=useRef(crypto.randomUUID()),lock=useRef(false),[busy,setBusy]=useState(false),[error,setError]=useState<unknown>(null),[result,setResult]=useState<BookingCreated|null>(null);
  async function submit(e:FormEvent){e.preventDefault();if(lock.current||result)return;lock.current=true;setBusy(true);setError(null);try{setResult(await createBooking({listing_id:listing.id,start_date:start,end_date:end},key.current));}catch(e){setError(e);}finally{setBusy(false);lock.current=false;}}
  return <div className="notice"><h2>Бронирование: {listing.title}</h2><p>{start} — {end}</p>{result?<div role="status"><p>Бронирование создано. {result.listing_title}. Итого: {result.total} ₽.</p><Link to="/bookings">Мои бронирования</Link></div>:<form onSubmit={submit}><button disabled={busy}>{busy?'Отправка…':'Подтвердить бронирование'}</button></form>}{error!==null&&<ErrorNotice error={error}/>}<button type="button" onClick={onClose}>Закрыть</button></div>;
}
function Search(){
  const auth=useAuth(),[start,setStart]=useState(today),[end,setEnd]=useState(today),[selected,setSelected]=useState<{listing:Listing;start:string;end:string}|null>(null),[submitted,setSubmitted]=useState({start:today(),end:today()});
  const {state,run}=useAsyncState<ListingList>();
  const load=()=>run(()=>searchListings(submitted.start,submitted.end));
  useEffect(()=>{void run(()=>searchListings(submitted.start,submitted.end));},[run,submitted]);
  return <section><h1>Найти инструмент</h1><form onSubmit={e=>{e.preventDefault();setSelected(null);setSubmitted({start,end});}}><label>Начало аренды<input type="date" required value={start} onChange={e=>setStart(e.target.value)}/></label><label>Конец аренды<input type="date" min={start} required value={end} onChange={e=>setEnd(e.target.value)}/></label><button>Найти</button></form>
  <AsyncBoundary state={state} isEmpty={d=>!d.items.length} empty={<p>Свободных инструментов нет. Выберите другие даты и нажмите «Найти».</p>} retry={load}>{d=><div className="cards">{d.items.map(item=><article key={item.id}><h2>{item.title}</h2><p>{item.category} {item.location}</p><p>{item.daily_rate} ₽/сутки · залог {item.deposit} ₽</p>{auth?<button onClick={()=>setSelected({listing:item,...submitted})}>Забронировать</button>:<Link to="/login">Войти для бронирования</Link>}</article>)}</div>}</AsyncBoundary>
  {selected&&<BookForm key={selected.listing.id+selected.start+selected.end} listing={selected.listing} start={selected.start} end={selected.end} onClose={()=>setSelected(null)}/>}</section>;
}
function BookingCard({booking,onChanged}:{booking:Booking;onChanged:()=>void}){
  const [reason,setReason]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState<unknown>(null);
  async function submit(e:FormEvent){e.preventDefault();if(busy)return;setBusy(true);setError(null);try{await cancelBooking(booking.id,reason);onChanged();}catch(e){setError(e);}finally{setBusy(false);}}
  return <article><h2>{booking.listing_title}</h2><p>{booking.start_date} — {booking.end_date}</p><p>Статус: {booking.status} · {booking.total} ₽</p>{['pending','approved'].includes(booking.status)&&<form onSubmit={submit}><label>Причина отмены<input required maxLength={500} value={reason} aria-invalid={Boolean(fieldMessage(error,"reason"))} aria-describedby={fieldMessage(error,"reason")? "reason-"+booking.id:undefined} onChange={e=>{setReason(e.target.value);setError(null);}}/>{fieldMessage(error,"reason")&&<span role="alert" id={"reason-"+booking.id}>{fieldMessage(error,"reason")}</span>}</label><button disabled={busy}>Отменить бронирование</button></form>}{error!==null&&<ErrorNotice error={error}/>}</article>;
}
function Bookings(){const {state,run}=useAsyncState<{items:Booking[]}>();useEffect(()=>{void run(myBookings);},[run]);return <section><h1>Мои бронирования</h1><AsyncBoundary state={state} isEmpty={d=>!d.items.length} empty={<p>У вас пока нет бронирований. <Link to="/">Найти инструмент</Link></p>} retry={()=>run(myBookings)}>{d=><div className="cards">{d.items.map(booking=><BookingCard key={booking.id} booking={booking} onChanged={()=>void run(myBookings)}/>)}</div>}</AsyncBoundary></section>;}
export function App(){const auth=useAuth();return <><header><Link className="brand" to="/">TutBerry</Link><nav aria-label="Основная навигация"><Link to="/">Инструменты</Link>{auth?<><Link to="/bookings">Мои бронирования</Link><button onClick={logout}>Выйти</button></>:<Link to="/login">Войти</Link>}</nav></header><main><Routes><Route path="/" element={<Search/>}/><Route path="/login" element={auth?<Navigate to="/" replace/>:<Login/>}/><Route path="/bookings" element={auth?<Bookings/>:<Navigate to="/login" replace/>}/><Route path="*" element={<Navigate to="/" replace/>}/></Routes></main></>;}
