// Read the original embedded data on demand, without evaluating archived scripts.
const loadPlates = document.querySelector('[data-gallery]');
const descriptions = {
 gh_north_east_zoom: 'North plaza and east roof garden',
 gh_north_aerial_full: 'North approach and campus axis',
 gh_se_east_aerial: 'Southeast aerial of the auditorium',
 gh_east_overhead: 'East tower and five vertical bays',
 gh_baike_se_closeup: 'Southeast corner of the east tower',
 gh_nw_ground_oblique: 'Colonnade viewed from the northwest',
 gh_roof_plan_fig4_fig5: 'Podium roof plans, 2008 structural paper',
 zb_east_official: 'East elevation in the university archive',
 zb_archdaily_west_aerial: 'Historic district viewed from the west',
 zb_osm_footprint: 'OpenStreetMap footprint, way 302897747',
 zb_bing_roof: 'Dormers on the rear roof slope',
 zb_east_opening: 'East return with two blind bays',
 zb_back_right: 'North portico and relief panels',
 xh_elev_ew: 'Measured west and east elevations',
 xh_plan_1f: 'Ground floor entrance and services',
 xh_plan_2f: 'Upper-floor stage wall',
 xh_east_door: 'East entrance and red doors',
 xh_west_wall: 'Five windows on the west wall',
 xh_side_coexist: 'Old hall and northern theater'
};
const names = {27:'Guanghua Towers',29:'Xianghui Hall',43:'Zibin Courtyard'};
loadPlates.onclick = async () => {
  loadPlates.disabled = true;
  try {
    const report = loadPlates.dataset.gallery;
    const technical = report === 'technical-report';
    const response = await fetch('./' + report + '.html');
    if (!response.ok) throw Error('Report unavailable');
    const prefix = technical ? 'const DATA = ' : 'const PLATES = ';
    const line = (await response.text()).split('\n').find(s => s.startsWith(prefix));
    const data = JSON.parse(line.slice(prefix.length).trim().replace(/;$/, ''));
    const plates = technical ? Object.keys(names).flatMap(id =>
      ['S0','S5'].map(stage => [data.images['ab_'+id+'_'+stage+'_south'].uri, names[id]+' · South, '+stage]))
      : data.map(p => [p.dataUri, names[p.building]+' · '+descriptions[p.id]]);
    const modal = document.createElement('dialog');
    const close = document.createElement('button');
    close.textContent='Close ×';
    const large = new Image();
    close.onclick = large.onclick = () => modal.close();
    modal.append(close,large);
    document.body.append(modal);
    const figures = plates.map(([src, label]) => {
      const fig = document.createElement('figure');
      const zoom = document.createElement('button');
      zoom.style.cssText='padding:0;background:none;width:100%';
      const img = new Image();
      img.alt = label;
      img.src = src;
      zoom.append(img);
      zoom.onclick = () => {
        large.src = src;
        large.alt = label;
        modal.setAttribute('aria-label',label);
        modal.showModal();
      };
      fig.append(zoom,label);
      return fig;
    });
    document.querySelector('.gallery').replaceChildren(...figures);
    loadPlates.hidden = true;
  } catch {
    loadPlates.textContent = 'Could not load the plates. Retry';
    loadPlates.disabled = false;
  }
};
