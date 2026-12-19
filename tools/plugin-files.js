const accessText={
 'player.read':'Can read your character and current vehicle',
 'vehicle.read':'Can read vehicle speed and condition',
 'graphics.draw':'Can draw on your HUD','graphics.assets':'Loads images from the mod',
 'input.read':'Reads controller input','input.focus':'May reserve D-pad, Cross and Circle while a menu is visible and play menu sounds',
 'ped.read':'Reads character state','animation.read':'Reads the current animation',
 'entity.read':'Reads object details','player.health':'Restores health or armor',
 'player.teleport':'Moves your character or vehicle','player.wanted':'Changes your wanted level',
 'player.protect':'Temporarily protects your character','blip.write':'Manages map markers',
 'world.time':'Changes game time','world.read':'Reads the clock and waypoint',
 'vehicle.repair':'Repairs your vehicle','storage.read':'Reads this mod’s settings',
 'storage.write':'Saves this mod’s settings','hud.notify':'Shows notifications'
};
// Studio and the offline installer use the same local approval and ZIP writer.
const PluginFiles=(()=>{
 const utf8=new TextEncoder();
 // The game download and the editable project each contain exactly two files.
 function zip(entries){
  const body=[],directory=[];
  let offset=0,centralSize=0;
  for(const [filename,content] of entries){
   const name=utf8.encode(filename),data=typeof content==='string'?utf8.encode(content):content;
   let crc=-1;
   for(const byte of data){
    crc^=byte;
    for(let i=0;i<8;i++)crc=(crc>>>1)^((crc&1)?0xedb88320:0);
   }
   const head=new Uint8Array(30),view=new DataView(head.buffer);
   view.setUint32(0,0x04034b50,true);view.setUint16(4,20,true);view.setUint16(6,0x800,true);
   view.setUint16(12,33,true);view.setUint32(14,~crc,true);
   view.setUint32(18,data.length,true);view.setUint32(22,data.length,true);view.setUint16(26,name.length,true);
   const index=new Uint8Array(46),iv=new DataView(index.buffer);
   iv.setUint32(0,0x02014b50,true);iv.setUint16(4,20,true);
   index.set(head.subarray(4),6);iv.setUint32(42,offset,true);
   body.push(head,name,data);directory.push(index,name);
   offset+=head.length+name.length+data.length;centralSize+=index.length+name.length;
  }
  const end=new Uint8Array(22),view=new DataView(end.buffer);
  view.setUint32(0,0x06054b50,true);view.setUint16(8,2,true);view.setUint16(10,2,true);
  view.setUint32(12,centralSize,true);view.setUint32(16,offset,true);
  return new Blob([...body,...directory,end],{type:'application/zip'});
 }
 async function gameFiles(plan,permissionOrder,advance){
  const {manifest,raw,filename}=plan;
  if(!globalThis.crypto?.subtle)throw Error('This browser cannot verify local files. Open this file in a current version of Safari or Chrome.');
  let flags=0;
  permissionOrder.forEach((key,i)=>{if(manifest.permissions.includes(key))flags|=1<<i});
  if(manifest.permissions.includes('world.time')&&advance)flags|=1<<17;
  const bytes=new Uint8Array(raw.length+4);
  new DataView(bytes.buffer).setUint32(0,flags,true);bytes.set(raw,4);
  const grant=new Uint8Array(36);grant.set(bytes.subarray(0,4));grant.set(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),4);
  return zip([[filename,raw],[filename+'.grant',grant]]);
 }
 return {zip,gameFiles};
})();
