import { inject, Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { ApiService } from './api.service';
import { WarehouseDocument } from '../../shared/models/document.models';

@Injectable({ providedIn: 'root' })
export class DocumentService {
  private api = inject(ApiService); private http = inject(HttpClient);
  list() { return this.api.get<WarehouseDocument[]>('/documents'); }
  upload(file: File) { const data = new FormData(); data.append('file', file); return this.http.post(`${this.api.baseUrl}/documents/upload`, data); }
  indexExisting() { return this.api.post('/documents/index-existing', { all_files: true, force: false }); }
}
