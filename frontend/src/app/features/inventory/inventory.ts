import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatPaginatorModule, PageEvent } from '@angular/material/paginator';
import { MatButtonModule } from '@angular/material/button';
import { InventoryService } from '../../core/services/inventory.service';
import { InventoryItem, riskLevels } from '../../shared/models/inventory.models';
import { downloadFile } from '../../shared/download';
import { LoadingSpinnerComponent } from '../../shared/components/loading-spinner/loading-spinner';

@Component({selector:'app-inventory',standalone:true,imports:[DecimalPipe,FormsModule,MatCardModule,MatFormFieldModule,MatInputModule,MatSelectModule,MatPaginatorModule,MatButtonModule,LoadingSpinnerComponent],template:`
<header class="page-header"><div><p class="eyebrow">Structured data</p><h1>Inventory Lookup</h1><p>Search 500 warehouse SKUs across locations and stock states.</p></div>
  <div class="inventory-actions">
    <button mat-stroked-button type="button" (click)="clearFilters()" [disabled]="!search() && !warehouse() && !status() && !risk() && !level()">Clear filters</button>
    <button mat-flat-button type="button" (click)="downloadCsv()" [disabled]="loading() || !!error() || !filtered().length">Download CSV</button>
  </div>
</header>
<section class="filters"><mat-form-field appearance="outline"><mat-label>Search SKU or item</mat-label><input matInput [ngModel]="search()" (ngModelChange)="setFilter(search,$event)"></mat-form-field>
  <mat-form-field appearance="outline"><mat-label>Inventory risk</mat-label>
    <mat-select [ngModel]="level()" (ngModelChange)="setFilter(level,$event)">
      <mat-option value="">All levels</mat-option>
      @for (name of levels; track name) { <mat-option [value]="name">{{name}}</mat-option> }
    </mat-select>
  </mat-form-field>
  <mat-form-field appearance="outline"><mat-label>Warehouse</mat-label><mat-select [ngModel]="warehouse()" (ngModelChange)="setFilter(warehouse,$event)"><mat-option value="">All warehouses</mat-option>@for(w of warehouses;track w){<mat-option [value]="w">{{w}}</mat-option>}</mat-select></mat-form-field><mat-form-field appearance="outline"><mat-label>Status</mat-label><mat-select [ngModel]="status()" (ngModelChange)="setFilter(status,$event)"><mat-option value="">All statuses</mat-option>@for(s of statuses;track s){<mat-option [value]="s">{{s}}</mat-option>}</mat-select></mat-form-field><mat-form-field appearance="outline"><mat-label>Stockout risk</mat-label><mat-select [ngModel]="risk()" (ngModelChange)="setFilter(risk,$event)"><mat-option value="">All risks</mat-option>@for(r of risks;track r){<mat-option [value]="r">{{r}}</mat-option>}</mat-select></mat-form-field></section>
@if(loading()){<app-loading-spinner/>}@else if(error()){<mat-card class="state"><h2>Inventory unavailable</h2><p>{{error()}}</p><button mat-stroked-button (click)="load()">Try again</button></mat-card>}@else if(!filtered().length){<mat-card class="state"><h2>No inventory records found</h2><p>Adjust the search or filters and try again.</p></mat-card>}@else{
<section class="charts" aria-label="Filtered inventory charts">
  <mat-card>
    <h2>Records by stock status</h2>
    <div class="distribution">
      <div class="ring" [style.background]="charts().gradient">
        <div><strong>{{ filtered().length | number }}</strong>{{ filtered().length === 1 ? 'record' : 'records' }}</div>
      </div>
      <div class="legend">
        @for (s of charts().statuses; track s.label) {
          <div><i [style.background]="s.color"></i>{{ s.label }} <b>{{ s.count | number }}</b></div>
        }
      </div>
    </div>
  </mat-card>
  <mat-card>
    <h2>Available units by warehouse</h2>
    <div class="bars">
      @for (w of charts().warehouses; track w.code) {
        <div>
          <div class="units">{{ w.code }} <b>{{ w.units | number }}</b></div>
          <div class="track" aria-hidden="true"><span [style.width.%]="w.width"></span></div>
        </div>
      }
    </div>
  </mat-card>
</section>
<mat-card><div class="table-wrap"><table><thead><tr>@for(c of columns;track c.key){<th>{{c.label}}</th>}</tr></thead><tbody>@for(item of paged();track item.sku+'-'+item.warehouse_code){<tr [class.high-risk]="riskClass(item.stockout_risk)==='high'">@for(c of columns;track c.key){<td>@if(c.key==='status'){<span class="badge" [class]="statusClass(item)">{{statusLabel(item)}}</span>}
  @else if(c.key==='risk_level'){<span class="badge inventory-risk" [class]="riskClass(item.risk_level || 'Unknown')">{{item.risk_level || 'Unknown'}}</span>}
  @else if(c.key==='stockout_risk'){<span class="badge risk" [class]="riskClass(item.stockout_risk)">{{item.stockout_risk}}</span>}@else { {{value(item,c.key)}} }</td>}</tr>}</tbody></table></div><mat-paginator [length]="filtered().length" [pageIndex]="page()" [pageSize]="pageSize()" [pageSizeOptions]="[10,25,50,100]" (page)="pageChange($event)" showFirstLastButtons/></mat-card>}
`,styles:[`
.inventory-actions { display: flex; gap: 8px; flex-wrap: wrap; align-items: flex-start; }
.charts { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr)); gap:16px; margin-bottom:20px }
.charts mat-card { padding:18px 20px; gap:16px; font-size:13px; font-variant-numeric:tabular-nums }
.charts h2 { margin:0; font-size:16px }
.distribution { display:flex; align-items:center; flex-wrap:wrap; gap:20px }
.ring { display:grid; place-items:center; width:116px; height:116px; border-radius:50% }
.ring div { display:grid; place-content:center; text-align:center; width:84px; height:84px; border-radius:50%; background:var(--mat-sys-surface) }
.ring strong { font-size:22px }
.legend { flex:1; min-width:128px; display:grid; gap:6px }
.legend div, .units { display:flex; align-items:center; gap:9px }
.charts b { margin-left:auto }
.legend i { width:10px; height:10px; border-radius:50% }
.bars { display:grid; gap:12px; margin:auto 0 }
.track { height:8px; background:var(--mat-sys-surface-container-highest); border-radius:6px; margin-top:5px }
.track span { display:block; height:100%; border-radius:inherit; background:#2096ad }
.badge.critical{background:#fee2e2;color:#b91c1c}
.badge.at-risk{background:#ffedd5;color:#c2410c}
.badge.healthy{background:#dcfce7;color:#166534}
.filters{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,160px),1fr));gap:14px}.filters mat-form-field{width:100%}mat-card{overflow:hidden}.state{text-align:center;padding:36px;color:#607486}.badge{display:inline-block;padding:4px 9px;border-radius:20px;background:#e5eef4;color:#315268;font-weight:700;font-size:11px;text-transform:capitalize}.low-stock,.high{background:#fee2e2;color:#a42b35}.available,.low{background:#dcfce7;color:#187047}.overstock,.medium{background:#fef3c7;color:#8a5a08}.blocked,.hold{background:#ede9fe;color:#6345a5}.high-risk{background:#fff5f5}.risk{text-transform:capitalize}.state h2{margin-bottom:5px}@media(max-width:1000px){.filters{grid-template-columns:1fr 1fr}}@media(max-width:650px){.filters{grid-template-columns:1fr}}`]})
export class InventoryComponent implements OnInit{
  private service=inject(InventoryService); items=signal<InventoryItem[]>([]); loading=signal(true); error=signal('');
  search=signal(''); warehouse=signal(''); status=signal(''); risk=signal(''); page=signal(0); pageSize=signal(25);
  readonly levels = riskLevels;
  level = signal('');
  warehouses=['WH-01','WH-02','WH-03']; statuses=['Available','Low Stock','Overstock','Blocked','Hold','Unknown']; risks=['high','medium','low'];
  columns=[{key:'sku',label:'SKU'},{key:'item_name',label:'Item'},{key:'warehouse_code',label:'Warehouse'},{key:'location_code',label:'Location'},{key:'available_qty',label:'Available'},{key:'reorder_point',label:'Reorder point'},{key:'risk_level',label:'Inventory risk'},{key:'reserved_qty',label:'Reserved'},{key:'on_hand_qty',label:'On hand'},{key:'stockout_risk',label:'Stockout risk'},{key:'status',label:'Status'}];
  filtered=computed(()=>this.items().filter(x=>(!this.level()||(x.risk_level || 'Unknown')===this.level())&&(!this.warehouse()||x.warehouse_code===this.warehouse())&&(!this.search()||`${x.sku} ${x.item_name}`.toLowerCase().includes(this.search().toLowerCase()))&&(!this.risk()||this.riskClass(x.stockout_risk)===this.risk().toLowerCase())&&(!this.status()||this.statusLabel(x).toLowerCase()===this.status().toLowerCase())));
  paged=computed(()=>this.filtered().slice(this.page()*this.pageSize(),(this.page()+1)*this.pageSize()));
  charts = computed(() => {
    const rows = this.filtered();
    const counts = new Map<string, number>();
    const quantities = new Map<string, number>();
    for (const row of rows) {
      const status = this.statusLabel(row);
      counts.set(status, (counts.get(status) ?? 0) + 1);
      quantities.set(row.warehouse_code, (quantities.get(row.warehouse_code) ?? 0) + (row.available_qty ?? 0));
    }
    const colors = ['#159a80', '#e05b59', '#e5a022', '#8868ce', '#6585ab', '#87939e'];
    const statuses = this.statuses.map((label, i) => ({ label, count: counts.get(label) ?? 0, color: colors[i] }))
      .filter(s => s.label !== 'Unknown' || s.count > 0);
    let end = 0;
    const stops = statuses.map(({ count, color }) => {
      const start = end;
      end += 100 * count / (rows.length || 1);
      return `${color} ${start}% ${end}%`;
    });
    const max = Math.max(1, ...quantities.values());
    const warehouses = Array.from(quantities, ([code, units]) => ({ code, units, width: 100 * units / max }))
      .sort((a, b) => a.code.localeCompare(b.code));
    return { statuses, gradient: `conic-gradient(${stops.join(', ')})`, warehouses };
  });
  clearFilters() {
    this.search.set('');
    this.warehouse.set('');
    this.status.set('');
    this.risk.set('');
    this.level.set('');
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
    downloadFile(csv, 'inventory.csv');
  }
  ngOnInit(){this.load()} load(){this.loading.set(true);this.error.set('');this.service.list().subscribe({next:x=>{this.items.set(x);this.loading.set(false)},error:()=>{this.error.set('The inventory API could not be reached.');this.loading.set(false)}})}
  setFilter(target:{set:(value:string)=>void},value:string){target.set(value);this.page.set(0)} pageChange(e:PageEvent){this.page.set(e.pageIndex);this.pageSize.set(e.pageSize)}
  value(item:InventoryItem,key:string){return (item as any)[key]} riskClass(value:string){return (value||'low').toLowerCase().replaceAll(' ','-')}
  statusLabel(item:InventoryItem){const raw=(item.status||'').toLowerCase();if(raw.includes('block'))return'Blocked';if(raw.includes('hold'))return'Hold';if(item.risk_level==='Unknown')return'Unknown';if(item.max_stock!=null&&item.available_qty>item.max_stock)return'Overstock';if(item.reorder_point!=null&&item.reorder_point>0&&item.available_qty!=null&&item.available_qty<=item.reorder_point)return'Low Stock';return'Available'} statusClass(item:InventoryItem){return this.statusLabel(item).toLowerCase().replaceAll(' ','-')}
}
