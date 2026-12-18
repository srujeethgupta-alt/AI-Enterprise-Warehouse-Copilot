import { TestBed } from '@angular/core/testing';
import { of } from 'rxjs';
import { InventoryService } from '../../core/services/inventory.service';
import { InventoryComponent } from './inventory';

describe('Inventory Lookup', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it('renders the server risk badges and filters independently of the original stockout risk', () => {
    const levels = ['Critical', 'At Risk', 'Healthy', 'Unknown'];
    const list = () => of(levels.map((risk_level, i) => ({
      sku: 'SKU-' + i, risk_level, stockout_risk: 'High', available_qty: i, reorder_point: i === 3 ? null : 1
    })));
    TestBed.configureTestingModule({ providers: [{ provide: InventoryService, useValue: { list } }] });
    const fixture = TestBed.createComponent(InventoryComponent);
    const component = fixture.componentInstance;
    fixture.detectChanges();
    const badges = Array.from<HTMLElement>(fixture.nativeElement.querySelectorAll('.inventory-risk'));
    expect(badges.map(b => b.textContent)).toEqual(levels);
    expect(badges.map(b => b.classList.contains(b.textContent!.toLowerCase().replace(' ', '-'))))
      .toEqual([true, true, true, true]);
    for (const level of levels) {
      component.page.set(1);
      component.setFilter(component.level, level);
      fixture.detectChanges();
      expect(component.page()).toBe(0);
      expect(component.filtered().map(row => row.risk_level)).toEqual([level]);
      expect(fixture.nativeElement.querySelector('.inventory-risk').textContent).toBe(level);
    }
    fixture.nativeElement.querySelector('header button[mat-stroked-button]').click();
    expect(component.level()).toBe('');
    expect(component.filtered()).toHaveLength(4);
  });

  it('charts matching records across pages and handles zero units and empty results', () => {
    const item = { sku: 'A', item_name: 'Valve', warehouse_code: 'WH-01', available_qty: 6, reorder_point: 2 };
    const list = () => of([item, { ...item, sku: 'B', available_qty: 1 },
      { ...item, sku: 'C', warehouse_code: 'WH-02', available_qty: 0, status: 'Blocked' }]);
    TestBed.configureTestingModule({ providers: [{ provide: InventoryService, useValue: { list } }] });
    const fixture = TestBed.createComponent(InventoryComponent);
    const component = fixture.componentInstance;
    component.pageSize.set(1);
    fixture.detectChanges();
    expect(component.charts().warehouses).toEqual([
      { code: 'WH-01', units: 7, width: 100 }, { code: 'WH-02', units: 0, width: 0 }
    ]);
    expect(component.charts().statuses.map(s => s.count)).toEqual([1, 1, 0, 1, 0]);
    component.setFilter(component.warehouse, 'WH-02');
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.ring strong').textContent).toBe('1');
    expect(component.charts().warehouses).toEqual([{ code: 'WH-02', units: 0, width: 0 }]);
    expect(component.charts().statuses.find(s => s.label === 'Blocked')?.count).toBe(1);
    component.setFilter(component.search, 'no match');
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.charts')).toBeNull();
  });

  it('clears all filters, returns to the first page and keeps the selected page size', () => {
    const item = { sku: 'A', item_name: 'Valve', warehouse_code: 'WH-01',
      available_qty: 0, reorder_point: 2, stockout_risk: 'High' };
    const list = vi.fn(() => of([item, { ...item, sku: 'B' },
      { ...item, sku: 'C', warehouse_code: 'WH-02' }]));
    TestBed.configureTestingModule({ providers: [{ provide: InventoryService, useValue: { list } }] });
    const fixture = TestBed.createComponent(InventoryComponent);
    const component = fixture.componentInstance;
    fixture.detectChanges();
    const clear: HTMLButtonElement = fixture.nativeElement.querySelector('header button[mat-stroked-button]');
    expect(clear.disabled).toBe(true);

    component.search.set('Valve');
    component.warehouse.set('WH-01');
    component.status.set('Low Stock');
    component.risk.set('high');
    component.pageSize.set(1);
    component.page.set(1);
    fixture.detectChanges();
    expect(component.paged()[0].sku).toBe('B');
    clear.click();
    fixture.detectChanges();

    expect(clear.disabled).toBe(true);
    expect(component.filtered()).toHaveLength(3);
    expect(component.paged().map(row => row.sku)).toEqual(['A']);
    expect(list).toHaveBeenCalledTimes(1);
  });

  it('downloads all matching pages with escaped values and the displayed stock status', async () => {
    const item = { sku: 'A', item_name: 'Valve, "XL"\nBlue', warehouse_code: 'WH-01', risk_level: 'Critical',
      location_code: 'B1', available_qty: 0, reorder_point: 2, status: 'Available' };
    const list = () => of([item, { ...item, sku: 'B', item_name: '=1+2' },
      { ...item, sku: 'C', warehouse_code: 'WH-02' },
      { ...item, sku: 'D', risk_level: 'Healthy', available_qty: 5 }]);
    TestBed.configureTestingModule({ providers: [{ provide: InventoryService, useValue: { list } }] });
    const fixture = TestBed.createComponent(InventoryComponent);
    const component = fixture.componentInstance;
    component.warehouse.set('WH-01');
    component.level.set('Critical');
    component.pageSize.set(1);
    fixture.detectChanges();

    const createObjectURL = vi.fn((_blob: Blob) => 'blob:inventory');
    const revokeObjectURL = vi.fn();
    vi.stubGlobal('URL', Object.assign(class extends URL {}, { createObjectURL, revokeObjectURL }));
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    const button: HTMLButtonElement = fixture.nativeElement.querySelector('header button[mat-flat-button]');
    button.click();
    expect(click.mock.contexts[0]).toMatchObject({ download: 'inventory.csv', href: 'blob:inventory' });
    const csv = await createObjectURL.mock.calls[0][0].text();
    expect(csv.replace(/^\uFEFF/, '')).toBe([
      'Product ID,Product Name,Warehouse Location,Available Quantity,Reorder Level,Stock Status',
      '"A","Valve, ""XL""\nBlue","WH-01 / B1","0","2","Low Stock"',
      `"B","'=1+2","WH-01 / B1","0","2","Low Stock"`
    ].join('\r\n'));
    await vi.waitFor(() => expect(revokeObjectURL).toHaveBeenCalledWith('blob:inventory'));

    component.search.set('no matches');
    fixture.detectChanges();
    expect(button.disabled).toBe(true);
    button.click();
    expect(createObjectURL).toHaveBeenCalledTimes(1);
    fixture.nativeElement.querySelector('header button[mat-stroked-button]').click();
    fixture.detectChanges();
    expect(button.disabled).toBe(false);
    expect(fixture.nativeElement.querySelector('table')).toBeTruthy();
  });
});
