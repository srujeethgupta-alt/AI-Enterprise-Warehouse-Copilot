import { Component, inject, signal } from '@angular/core';
import { FormControl, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatSnackBar } from '@angular/material/snack-bar';
import { downloadFile } from '../../shared/download';
import { ChatService } from '../../core/services/chat.service';
import { ChatMessage, ChatRoute, StreamEvent } from '../../shared/models/chat.models';
import { CitationCardComponent } from '../../shared/components/citation-card/citation-card';

@Component({selector:'app-chat',standalone:true,imports:[ReactiveFormsModule,MatCardModule,MatFormFieldModule,MatInputModule,MatButtonModule,MatIconModule,MatSlideToggleModule,MatProgressBarModule,CitationCardComponent],template:`
<header class="page-header"><div><p class="eyebrow">AI workspace</p><h1>Copilot Chat</h1><p>Ask grounded questions across warehouse documents and operational inventory.</p></div><div class="chat-actions">
  <button mat-stroked-button type="button" [disabled]="!messages().length || loading()" (click)="downloadChat()"><mat-icon>download</mat-icon>Download chat</button>
  <button mat-stroked-button [disabled]="!messages().length||loading()" (click)="clearChat()"><mat-icon>delete_sweep</mat-icon>Clear chat</button><mat-slide-toggle [checked]="streaming()" [disabled]="loading()" (change)="streaming.set($event.checked)">Streaming</mat-slide-toggle></div></header>
<section class="suggestions">@for(q of testQuestions;track q){<button mat-stroked-button (click)="useQuestion(q)">{{q}}</button>}</section>
<mat-card class="chat-panel"><div class="messages">@if(!messages().length){<div class="empty"><mat-icon>forum</mat-icon><h2>How can I help your warehouse team?</h2><p>Choose a suggested question or enter your own.</p></div>}
@for(message of messages();track $index){<div class="message" [class.user]="message.role==='user'"><div class="bubble"><div class="message-head"><strong>{{message.role==='user'?'You':'Warehouse Copilot'}}</strong>@if(message.route){<span class="route {{message.route}}">{{routeLabel(message.route)}}</span>}@if(message.streaming){<span class="stream-state"><i></i>Streaming</span>}</div>@if(message.content){<p>{{message.content}}</p>}@else if(message.streaming){<p class="typing"><span></span><span></span><span></span></p>}
@if(message.documents?.length){<div class="docs"><strong>Retrieved sources</strong><span>{{message.documents?.join(', ')}}</span></div>}
@if(message.data?.length){<div class="table-wrap"><table><thead><tr>@for(col of dataColumns(message.data!);track col){<th>{{col}}</th>}</tr></thead><tbody>@for(row of message.data!.slice(0,10);track $index){<tr>@for(col of dataColumns(message.data!);track col){<td>{{row[col]}}</td>}</tr>}</tbody></table></div>}
@if(message.citations?.length){<section class="sources"><h3>Sources</h3><div class="citation-list">@for(citation of message.citations;track citation.chunk_id){<app-citation-card [citation]="citation"/>}</div></section>}
</div></div>}@if(loading()&&!streaming()){<div class="loading-label"><mat-progress-bar mode="indeterminate"/><span>Warehouse Copilot is preparing a grounded answer…</span></div>}</div>
<form class="composer" (submit)="$event.preventDefault(); send()"><mat-form-field appearance="outline"><mat-label>Ask about SOPs, inventory, exceptions or replenishment</mat-label><textarea matInput rows="2" [formControl]="question" (keydown.control.enter)="send()"></textarea></mat-form-field><button mat-flat-button type="submit" [disabled]="question.invalid||loading()"><mat-icon>send</mat-icon>Send</button></form></mat-card>`,styles:[`
.page-header{align-items:center}.chat-actions{flex:0 0 auto;max-width:100%;display:flex;align-items:center;gap:12px;flex-wrap:wrap;justify-content:flex-end}.chat-actions button{white-space:nowrap}.suggestions{display:flex;gap:8px;overflow:auto;padding-bottom:14px}.suggestions button{flex-shrink:0;white-space:nowrap;font-size:12px}.chat-panel{height:calc(100vh - 245px);min-height:520px;display:flex;flex-direction:column;overflow:hidden}.messages{padding:22px;overflow:auto;flex:1}.empty{text-align:center;color:#718295;padding:70px 20px}.empty mat-icon{font-size:48px;width:48px;height:48px;color:#38a0bd}.message{display:flex;margin-bottom:18px}.message.user{justify-content:flex-end}.bubble{max-width:86%;background:#f0f5f8;border-radius:4px 16px 16px;padding:14px 16px;border:1px solid #e2eaef}.user .bubble{background:#176b87;color:white;border:0;border-radius:16px 4px 16px 16px}.message-head{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.route{font-size:10px;text-transform:uppercase;border-radius:20px;padding:3px 8px;background:#e5eef4;color:#315268}.route.document_rag{background:#dbeafe;color:#1d4f91}.route.inventory_lookup{background:#e0f2fe;color:#075985}.route.low_stock{background:#fee2e2;color:#a42b35}.route.replenishment{background:#fef3c7;color:#8a5a08}.route.hybrid{background:#ede9fe;color:#6345a5}.stream-state{font-size:11px;color:#1683a0}.stream-state i{display:inline-block;width:7px;height:7px;border-radius:50%;background:#22c55e;margin-right:5px;animation:pulse 1s infinite}.bubble p{white-space:pre-wrap;line-height:1.55;margin-bottom:4px}.docs{display:grid;margin-top:12px;font-size:12px;padding:8px;background:#fff;border-radius:6px;color:#526879}.sources{margin-top:14px}.sources h3{font-size:13px;margin:0 0 7px}.citation-list{display:grid;gap:6px}.table-wrap{overflow:auto;max-height:300px;margin-top:12px;background:white;border-radius:8px}table{border-collapse:collapse;font-size:11px;min-width:750px}th,td{padding:8px;border-bottom:1px solid #e7ebef;text-align:left}th{background:#edf3f6}.composer{display:grid;grid-template-columns:1fr auto;gap:12px;padding:16px;border-top:1px solid #e3e9ee;background:white}.composer mat-form-field{width:100%}.composer button{height:56px}.typing span{display:inline-block;width:7px;height:7px;margin:0 3px;border-radius:50%;background:#6d8796;animation:pulse 1s infinite}.typing span:nth-child(2){animation-delay:.15s}.typing span:nth-child(3){animation-delay:.3s}.loading-label{display:grid;gap:6px;color:#647789;font-size:12px}.loading-label span{padding:0 22px}.data-table{margin-top:10px}@keyframes pulse{50%{opacity:.3}}@media(max-width:1160px){.page-header{align-items:flex-start;flex-direction:column;gap:12px}}@media(max-width:800px){.bubble{max-width:96%}.composer{grid-template-columns:1fr}.chat-panel{height:auto}.chat-actions{justify-content:flex-start}}
`]})
export class ChatComponent{private service=inject(ChatService);private snack=inject(MatSnackBar);question=new FormControl('',{nonNullable:true,validators:[Validators.required]});streaming=signal(true);loading=signal(false);messages=signal<ChatMessage[]>([]);testQuestions=['What should I do if damaged goods are found during receiving?','What is the difference between available quantity and reserved quantity?','Show low-stock items in WH-01.','Where is SKU-1042 located?','Which items need replenishment?','Which low-stock items need reorder and what is the reorder point rule?'];useQuestion(q:string){if(this.loading())return;this.question.setValue(q);this.send()}clearChat(){this.messages.set([])}routeLabel(route:ChatRoute){return route.replaceAll('_',' ')}dataColumns(rows:Record<string,unknown>[]){return rows.length?Object.keys(rows[0]).slice(0,9):[]}
  downloadChat() {
    if (this.loading() || !this.messages().length) return;
    const turns = this.messages().map(message => {
      const lines = [message.role === 'user' ? 'You' : 'Warehouse Copilot', message.content];
      if (message.documents?.length) lines.push('Retrieved sources: ' + message.documents.join(', '));
      if (message.data?.length) {
        const columns = this.dataColumns(message.data);
        lines.push('', columns.join('\t'));
        for (const row of message.data.slice(0, 10)) {
          lines.push(columns.map(key => row[key] ?? '').join('\t'));
        }
      }
      if (message.citations?.length) {
        lines.push('', 'Sources', ...message.citations.map(c => `- ${c.document}, page ${c.page}`));
      }
      return lines.join('\n');
    });
    const transcript = new Blob([turns.join('\n\n')], { type: 'text/plain;charset=utf-8' });
    downloadFile(transcript, 'warehouse-conversation.txt');
  }

send(){const text=this.question.value.trim();if(!text||this.loading())return;this.messages.update(m=>[...m,{role:'user',content:text}]);this.question.setValue('');this.loading.set(true);if(!this.streaming()){this.service.query({question:text,top_k:3,limit:10}).subscribe({next:r=>{this.messages.update(m=>[...m,{role:'assistant',content:r.answer,route:r.route_used,data:r.data,citations:r.citations,documents:[...new Set(r.retrieved_chunks.map(x=>x.filename))]}]);this.loading.set(false)},error:e=>this.fail(e)})}else{const assistant:ChatMessage={role:'assistant',content:'',data:[],citations:[],documents:[],streaming:true};this.messages.update(m=>[...m,assistant]);this.service.streamChat({question:text,top_k:3,limit:10},event=>this.handleEvent(assistant,event),e=>{assistant.streaming=false;this.fail(e)},()=>{assistant.streaming=false;this.messages.update(m=>[...m]);this.loading.set(false)})}}
private handleEvent(message:ChatMessage,event:StreamEvent){if(event.event==='route')message.route=event.data.route_used as ChatRoute;if(event.event==='message')message.content+=(message.content?' ':'')+event.data.content;if(event.event==='data')message.data=event.data.data;if(event.event==='retrieval')message.documents=event.data.documents;if(event.event==='citations')message.citations=event.data.citations;if(event.event==='error')this.snack.open(event.data.message,'Dismiss',{duration:4000});this.messages.update(m=>[...m])}private fail(e:any){this.loading.set(false);this.snack.open(e?.error?.detail||e?.message||'Chat request failed','Dismiss',{duration:4000})}}
