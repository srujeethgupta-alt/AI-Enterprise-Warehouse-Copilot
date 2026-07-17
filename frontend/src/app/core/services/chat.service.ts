import { inject, Injectable } from '@angular/core';
import { ApiService } from './api.service';
import { ChatRequest, ChatResponse, StreamEvent } from '../../shared/models/chat.models';

@Injectable({ providedIn: 'root' })
export class ChatService {
  private api = inject(ApiService);
  query(request: ChatRequest) { return this.api.post<ChatResponse>('/chat/query', request); }

  streamChat(request: ChatRequest, onEvent: (event: StreamEvent) => void, onError: (error: Error) => void, onDone: () => void) {
    const controller = new AbortController();
    void (async () => {
      try {
        const response = await fetch(`${this.api.baseUrl}/chat/stream`, {
          method: 'POST', signal: controller.signal,
          headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${localStorage.getItem('warehouse_copilot_token') || ''}` },
          body: JSON.stringify(request),
        });
        if (!response.ok || !response.body) throw new Error(`Streaming request failed (${response.status})`);
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        while (true) {
          const { value, done } = await reader.read();
          buffer += decoder.decode(value, { stream: !done }).replace(/\r\n/g, '\n');
          const blocks = buffer.split('\n\n');
          buffer = blocks.pop() || '';
          for (const block of blocks) {
            let event = 'message'; const data: string[] = [];
            for (const line of block.split('\n')) {
              if (line.startsWith('event:')) event = line.slice(6).trim();
              if (line.startsWith('data:')) data.push(line.slice(5).trim());
            }
            if (data.length) onEvent({ event: event as StreamEvent['event'], data: JSON.parse(data.join('\n')) });
          }
          if (done) break;
        }
        onDone();
      } catch (error) {
        if (!controller.signal.aborted) onError(error instanceof Error ? error : new Error('Streaming failed'));
      }
    })();
    return controller;
  }
}
