import * as T from 'three';

window.createCampus = function(canvas) {
    const renderer = new T.WebGLRenderer({canvas,antialias:true,alpha:true});
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = T.PCFShadowMap;
    renderer.setPixelRatio(Math.min(devicePixelRatio,1.7));
    const scene = new T.Scene();
    const camera = new T.OrthographicCamera(-1,1,1,-1,.1,110);
    const groups = new Map();
    const cube = new T.BoxGeometry();
    const drum = new T.CylinderGeometry(1,1,1,48);
    const roof = new T.CylinderGeometry(.03,1,1,64);
    const shaft = new T.CylinderGeometry(.86,1,1,32);
    const material = new T.MeshStandardMaterial({roughness:.68,metalness:.12});
    const stone=0x38393c, edge=0x535457, glass=0x101216, metal=0x69686a;
    function part(shape,x,y,z,w,h,d,color,rx=0,ry=0,rz=0) {
        const object=new T.Object3D();
        object.position.set(x,y,z);
        object.scale.set(w,h,d);
        object.rotation.set(rx,ry,rz);
        object.updateMatrix();
        if(!groups.has(shape)) groups.set(shape,[]);
        groups.get(shape).push([object.matrix,new T.Color(color)]);
    }
    function box(...args){part(cube,...args);}
    function round(x,y,z,r,h,color){part(drum,x,y,z,r,h,r,color);}
    // Four wings enclosing the courtyard and the transverse hall.
    function wing(x,z,w,d,h) {
        box(x,h/2,z,w,h,d,stone);
        box(x,.16,z,w+.12,.32,d+.12,edge);
        for(const y of [1.06,h-.38,h]) box(x,y,z,w+.18,.085,d+.18,edge);
        const alongX=w>d;
        const length=Math.max(w,d), width=Math.min(w,d);
        for(const side of [-1,1]){
            const pitch=.22;
            const offset=side*width/4;
            box(x+(alongX?0:offset),h+.17,z+(alongX?offset:0),
                alongX?w:width*.53,.1,alongX?width*.53:d,0x242528,
                alongX?side*pitch:0,0,alongX?0:-side*pitch);
            const bays=Math.floor(length/.82);
            for(let i=0;i<bays;i++){
                const p=(i+.5)*length/bays-length/2;
                const wx=x+(alongX?p:side*w/2), wz=z+(alongX?side*d/2:p);
                for(let floor=0;floor<3;floor++){
                    const y=.61+floor*(h-.48)/3;
                    box(wx,y,wz,alongX?.38:.045,.7,alongX?.045:.38,glass);
                    box(wx,y-.37,wz,alongX?.48:.11,.055,alongX?.11:.48,edge);
                    box(wx,y,wz,alongX?.023:.06,.7,alongX?.06:.023,metal);
                }
            }
        }
        for(let i=0;i<length;i+=.42){
            box(x+(alongX?i-length/2:0),h+.19,z+(alongX?0:i-length/2),
                alongX?.018:width,.025,alongX?width:.018,stone);
        }
    }
    wing(0,4.05,16,2.4,3.7);
    wing(0,-4.05,16,2.4,3.7);
    for(const side of [-1,1]){
        wing(side*6.82,0,2.36,5.7,3.7);
        wing(side*3.9,0,3.55,1.65,3.25);
        box(side*4.95,2.16,5.8,.72,4.32,1.2,edge);
        for(let i=0;i<4;i++) round(side*(1+i*1.5),4.12,-4,.09,.46,metal);
    }
    round(0,1.72,0,2.39,3.44,stone);
    round(0,3.44,0,2.46,.12,edge);
    part(roof,0,3.82,0,2.46,.74,2.46,0x28292d);
    round(0,4.14,0,1.33,.66,glass);
    for(let i=0;i<48;i++){
        const a=i*Math.PI/24;
        round(Math.cos(a)*1.33,4.14,Math.sin(a)*1.33,.021,.68,metal);
    }
    round(0,4.47,0,1.4,.08,edge);
    part(roof,0,4.75,0,1.42,.56,1.42,stone);
    // Eight fluted columns, stepped plinths, capitals and entrance doors.
    for(let i=0;i<6;i++) box(0,.035+i*.065,6.2-i*.12,10.8-i*.13,.07,2.25-i*.24,edge);
    for(let i=0;i<8;i++){
        const x=(i-3.5)*1.16;
        box(x,.46,6,.56,.22,.56,edge);
        round(x,.64,6,.263,.14,metal);
        part(shaft,x,2.28,6,.198,3.2,.198,edge);
        for(let k=0;k<24;k++){
            const a=k*Math.PI/12;
            round(x+.18*Math.cos(a),2.28,6+.18*Math.sin(a),.011,3.08,metal);
        }
        for(let k=0;k<4;k++) round(x,3.87+k*.065,6,.21+k*.024,.065,k%2?metal:edge);
        box(x,4.12,6,.59,.1,.59,edge);
    }
    for(let i=-3;i<=3;i++) box(i*1.16,1.04,5.27,.67,1.35,.09,glass);
    box(0,4.46,5.57,10.63,.7,1.79,stone);
    for(const y of [4.18,4.76,4.88]) box(0,y,5.57,10.84,.09,1.96,edge);
    for(let i=-41;i<=41;i++) box(i*.125,4.69,6.49,.05,.085,.07,metal);
    part(drum,0,4.47,6.49,.19,.075,.19,0xb18a4c,Math.PI/2);
    for(let i=-32;i<=32;i++) box(i*.16,5.01,6.35,.012,.24,.012,metal);
    box(0,5.13,6.35,10.25,.018,.018,metal);
    for(const [geometry,items] of groups){
        const mesh=new T.InstancedMesh(geometry,material,items.length);
        items.forEach(([matrix,color],i)=>{mesh.setMatrixAt(i,matrix);mesh.setColorAt(i,color);});
        mesh.castShadow=mesh.receiveShadow=true;
        scene.add(mesh);
    }
    const key=new T.DirectionalLight(0xfff8ed,3.2);
    key.position.set(-9,17,12);
    key.castShadow=true;
    Object.assign(key.shadow.camera,{left:-14,right:14,top:14,bottom:-14,near:.1,far:60});
    key.shadow.camera.updateProjectionMatrix();
    key.shadow.mapSize.set(2048,2048);
    key.shadow.normalBias=.018;
    scene.add(key,new T.HemisphereLight(0xe7efff,0x969294,1.8));
    renderer.shadowMap.autoUpdate=false;
    renderer.shadowMap.needsUpdate=true;
    return {
        resize(w,h){
            if(!w||!h)return;
            renderer.setSize(w,h,false);
            const half=Math.max(10.25,7.8*w/h);
            Object.assign(camera,{left:-half,right:half,top:half*h/w,bottom:-half*h/w});
            camera.updateProjectionMatrix();
        },
        draw(a, tilt = 0){
            const elevation = .38 + tilt;
            camera.position.set(38*Math.sin(a),2.1+38*Math.tan(elevation),38*Math.cos(a));
            camera.lookAt(0,2.1,0);
            renderer.render(scene,camera);
        },
        dispose(){
            scene.children.forEach(obj=>{if(obj.isInstancedMesh)obj.dispose();});
            groups.forEach((_,geometry)=>geometry.dispose());
            material.dispose();
            key.shadow.dispose();
            renderer.dispose();
        }
    };
};
