import { TestBed } from '@angular/core/testing';
import { ChatService } from '../../core/services/chat.service';
import { ChatComponent } from './chat';

describe('Conversation download', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it('exports the current chat with sources and visible data only after streaming finishes', async () => {
    TestBed.configureTestingModule({ providers: [{ provide: ChatService, useValue: {} }] });
    const fixture = TestBed.createComponent(ChatComponent);
    const chat = fixture.componentInstance;
    const createObjectURL = vi.fn((_blob: Blob) => 'blob:chat');
    const revokeObjectURL = vi.fn();
    vi.stubGlobal('URL', Object.assign(class extends URL {}, { createObjectURL, revokeObjectURL }));
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    fixture.detectChanges();
    const button: HTMLButtonElement = fixture.nativeElement.querySelector('.chat-actions button');
    expect(button.disabled).toBe(true);
    chat.loading.set(true);
    chat.messages.set([
      { role: 'user', content: 'Check stock' },
      { role: 'assistant', content: 'Ready ✓\nSee details', documents: ['SOP.pdf'],
        data: [{ sku: 'A', available: 0 }], citations: [{ document: 'SOP.pdf', page: 4, chunk_id: 'internal' }] }
    ]);
    fixture.detectChanges();
    expect(button.disabled).toBe(true);
    chat.loading.set(false);
    fixture.detectChanges();
    button.click();
    expect(click).toHaveBeenCalledOnce();
    expect(click.mock.contexts[0]).toMatchObject({ download: 'warehouse-conversation.txt', href: 'blob:chat' });
    const [file] = createObjectURL.mock.calls[0];
    expect(await file.text()).toBe('You\nCheck stock\n\nWarehouse Copilot\nReady ✓\nSee details\n' +
      'Retrieved sources: SOP.pdf\n\nsku\tavailable\nA\t0\n\nSources\n- SOP.pdf, page 4');
    await vi.waitFor(() => expect(revokeObjectURL).toHaveBeenCalledWith('blob:chat'));
    chat.clearChat();
    fixture.detectChanges();
    expect(button.disabled).toBe(true);
  });
});
