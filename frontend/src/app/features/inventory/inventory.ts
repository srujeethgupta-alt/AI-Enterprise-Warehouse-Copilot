import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatPaginatorModule, PageEvent } from '@angular/material/paginator';
import { MatButtonModule } from '@angular/material/button';
import { InventoryService } from '../../core/services/inventory.service';
import { InventoryItem } from '../../shared/models/inventory.models';
import { LoadingSpinnerComponent } from '../../shared/components/loading-spinner/loading-spinner';

@Component({selector:'app-inventory',standalone:true,imports:[FormsModule,MatCardModule,MatFormFieldModule,MatInputModule,MatSelectModule,MatPaginatorModule,MatButtonModule,LoadingSpinnerComponent],template:`
<header class="page-header"><div><p class="eyebrow">Structured data</p><h1>Inventory Lookup</h1><p>Search 500 warehouse SKUs across locations and stock states.</p></div>
  <div class="inventory-actions">
    <button mat-stroked-button type="button" (click)="clearFilters()" [disabled]="!search() && !warehouse() && !status() && !risk()">Clear filters</button>
    <button mat-flat-button type="button" (click)="downloadCsv()" [disabled]="loading() || !!error() || !filtered().length">Download CSV</button>
  </div>
</header>
<section class="filters"><mat-form-field appearance="outline"><mat-label>Search SKU or item</mat-label><input matInput [ngModel]="search()" (ngModelChange)="setFilter(search,$event)"></mat-form-field><mat-form-field appearance="outline"><mat-label>Warehouse</mat-label><mat-select [ngModel]="warehouse()" (ngModelChange)="setFilter(warehouse,$event)"><mat-option value="">All warehouses</mat-option>@for(w of warehouses;track w){<mat-option [value]="w">{{w}}</mat-option>}</mat-select></mat-form-field><mat-form-field appearance="outline"><mat-label>Status</mat-label><mat-select [ngModel]="status()" (ngModelChange)="setFilter(status,$event)"><mat-option value="">All statuses</mat-option>@for(s of statuses;track s){<mat-option [value]="s">{{s}}</mat-option>}</mat-select></mat-form-field><mat-form-field appearance="outline"><mat-label>Stockout risk</mat-label><mat-select [ngModel]="risk()" (ngModelChange)="setFilter(risk,$event)"><mat-option value="">All risks</mat-option>@for(r of risks;track r){<mat-option [value]="r">{{r}}</mat-option>}</mat-select></mat-form-field></section>
@if(loading()){<app-loading-spinner/>}@else if(error()){<mat-card class="state"><h2>Inventory unavailable</h2><p>{{error()}}</p><button mat-stroked-button (click)="load()">Try again</button></mat-card>}@else if(!filtered().length){<mat-card class="state"><h2>No inventory records found</h2><p>Adjust the search or filters and try again.</p></mat-card>}@else{<mat-card><div class="table-wrap"><table><thead><tr>@for(c of columns;track c.key){<th>{{c.label}}</th>}</tr></thead><tbody>@for(item of paged();track item.sku+'-'+item.warehouse_code){<tr [class.high-risk]="riskClass(item.stockout_risk)==='high'">@for(c of columns;track c.key){<td>@if(c.key==='status'){<span class="badge" [class]="statusClass(item)">{{statusLabel(item)}}</span>}@else if(c.key==='stockout_risk'){<span class="badge risk" [class]="riskClass(item.stockout_risk)">{{item.stockout_risk}}</span>}@else { {{value(item,c.key)}} }</td>}</tr>}</tbody></table></div><mat-paginator [length]="filtered().length" [pageIndex]="page()" [pageSize]="pageSize()" [pageSizeOptions]="[10,25,50,100]" (page)="pageChange($event)" showFirstLastButtons/></mat-card>}
`,styles:[`
.inventory-actions { display: flex; gap: 8px; flex-wrap: wrap; align-items: flex-start; }
.filters{display:grid;grid-template-columns:repeat(4,minmax(170px,1fr));gap:14px}.filters mat-form-field{width:100%}mat-card{overflow:hidden}.state{text-align:center;padding:36px;color:#607486}.badge{display:inline-block;padding:4px 9px;border-radius:20px;background:#e5eef4;color:#315268;font-weight:700;font-size:11px;text-transform:capitalize}.low-stock,.high{background:#fee2e2;color:#a42b35}.available,.low{background:#dcfce7;color:#187047}.overstock,.medium{background:#fef3c7;color:#8a5a08}.blocked,.hold{background:#ede9fe;color:#6345a5}.high-risk{background:#fff5f5}.risk{text-transform:capitalize}.state h2{margin-bottom:5px}@media(max-width:1000px){.filters{grid-template-columns:1fr 1fr}}@media(max-width:650px){.filters{grid-template-columns:1fr}}`]})
export class InventoryComponent implements OnInit{
  private service=inject(InventoryService); items=signal<InventoryItem[]>([]); loading=signal(true); error=signal('');
  search=signal(''); warehouse=signal(''); status=signal(''); risk=signal(''); page=signal(0); pageSize=signal(25);
  warehouses=['WH-01','WH-02','WH-03']; statuses=['Available','Low Stock','Overstock','Blocked','Hold']; risks=['high','medium','low'];
  columns=[{key:'sku',label:'SKU'},{key:'item_name',label:'Item'},{key:'warehouse_code',label:'Warehouse'},{key:'location_code',label:'Location'},{key:'available_qty',label:'Available'},{key:'reserved_qty',label:'Reserved'},{key:'on_hand_qty',label:'On hand'},{key:'reorder_point',label:'Reorder point'},{key:'stockout_risk',label:'Risk'},{key:'status',label:'Status'}];
  filtered=computed(()=>this.items().filter(x=>(!this.warehouse()||x.warehouse_code===this.warehouse())&&(!this.search()||`${x.sku} ${x.item_name}`.toLowerCase().includes(this.search().toLowerCase()))&&(!this.risk()||this.riskClass(x.stockout_risk)===this.risk().toLowerCase())&&(!this.status()||this.statusLabel(x).toLowerCase()===this.status().toLowerCase())));
  paged=computed(()=>this.filtered().slice(this.page()*this.pageSize(),(this.page()+1)*this.pageSize()));
  clearFilters() {
    this.search.set('');
    this.warehouse.set('');
    this.status.set('');
    this.risk.set('');
    this.page.set(0);
  }
  downloadCsv() {
    const items = this.filtered();
    if (!items.length) return;

    const rows = items.map(item => [
      item.sku, item.item_name, [item.warehouse_code, item.location_code].filter(Boolean).join(' / '),
      item.available_qty, item.reorder_point, this.statusLabel(item)
    ].map(value => {
      // Keep spreadsheet applications from interpreting text as a formula.
      const prefix = typeof value === 'string' && /^\s*[=+@-]/.test(value) ? "'" : '';
      return `"${prefix}${String(value ?? '').replaceAll('"', '""')}"`;
    }).join(','));

    const header = 'Product ID,Product Name,Warehouse Location,Available Quantity,Reorder Level,Stock Status';
    const csv = new Blob(['\uFEFF', header, '\r\n', rows.join('\r\n')], { type: 'text/csv;charset=utf-8' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(csv);
    link.download = 'inventory.csv';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 0);
  }
  ngOnInit(){this.load()} load(){this.loading.set(true);this.error.set('');this.service.list().subscribe({next:x=>{this.items.set(x);this.loading.set(false)},error:()=>{this.error.set('The inventory API could not be reached.');this.loading.set(false)}})}
  setFilter(target:{set:(value:string)=>void},value:string){target.set(value);this.page.set(0)} pageChange(e:PageEvent){this.page.set(e.pageIndex);this.pageSize.set(e.pageSize)}
  value(item:InventoryItem,key:string){return (item as any)[key]} riskClass(value:string){return (value||'low').toLowerCase().replaceAll(' ','-')}
  statusLabel(item:InventoryItem){const raw=(item.status||'').toLowerCase();if(raw.includes('block'))return'Blocked';if(raw.includes('hold'))return'Hold';if(item.max_stock!=null&&item.available_qty>item.max_stock)return'Overstock';if(item.available_qty<=item.reorder_point)return'Low Stock';return'Available'} statusClass(item:InventoryItem){return this.statusLabel(item).toLowerCase().replaceAll(' ','-')}
}
