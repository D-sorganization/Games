#version 330
in vec3 point, uv;
uniform sampler2DArray atlas;
uniform sampler2D sky;
uniform float heading,shift;
uniform vec3 eye;
uniform vec4 lamps[4];
uniform vec4 tints[4];
uniform float time;
uniform sampler2D shadowMap;
uniform float mapSize;
uniform vec3 mist;
uniform int biome;
layout(location=0) out vec4 color;
layout(location=1) out float depth;
void main() {
    int id = int(uv.z+.5);
    if(id==10){
        vec2 coord=vec2(heading+uv.x*.25,1.+(uv.y-.5-.5*shift)*720./810.);
        float fog=smoothstep(.94,1.15,coord.y);
        coord.y=1.-abs(1.-coord.y);
        color=vec4(mix(texture(sky,coord).bgr,mist.bgr,fog),0.);
        depth=1000.;
        return;
    }
    vec2 st = uv.xy;
    vec3 n = normalize(cross(dFdx(point),dFdy(point)));
    vec3 v = normalize(eye-point);
    if (dot(n,v)<0.) n=-n;
    if (id==2 || id==3) {
        st += time*vec2(.067,.024) + .018*sin(point.yx*9.+time*2.3);
        n.xy += .18*sin(point.yx*23.+time*3.);
    }
    if(id==4) {
        // Distant nebulae slide slowly under the bridge as the player moves.
        st = point.xy*.085+v.xy*.56+time*.007;
    }
    if(id==7) st+=vec2(.014*sin(uv.y*22.+time*4.),-time*.53);
    vec3 albedo=texture(atlas,vec3(st,uv.z)).rgb;
    if(id==6) {
        vec3 w=pow(abs(n),vec3(4.));
        w/=dot(w,vec3(1.));
        vec3 t=point*.63;
        albedo=texture(atlas,vec3(t.xy,6.)).rgb*w.z+texture(atlas,vec3(t.xz,6.)).rgb*w.y+texture(atlas,vec3(t.yz,6.)).rgb*w.x;
    }
    vec2 field=texture(shadowMap,(point.xy+n.xy*.09)/mapSize).rg;
    float ground=1.-smoothstep(.05,.95,abs(point.z-field.y));
    float visibility=mix(1.,field.r,ground);
    vec3 key=normalize(vec3(.54,-.41,.74));
    // A height derivative adds shallow relief without displacing silhouettes.
    float lum=dot(albedo,vec3(.28,.61,.11));
    vec3 relief=cross(n,normalize(dFdx(point)))*dFdy(lum)-
                cross(n,normalize(dFdy(point)))*dFdx(lum);
    if(id==0 || id==6 || id==8 || id==9) n=normalize(n+.84*relief);
    float sun=max(0.,dot(n,key));
    vec3 light=vec3(.48,.56,.73)+vec3(.83,.75,.64)*sun;
    light*=mix(vec3(.28,.46,.64),vec3(1.),visibility*visibility);
    if(id==1) light*=1.57;
    if(id==0 && abs(n.z)<.5) {
        float crown=1.-smoothstep(.0,.028,st.y);
        light*=.58+.44*smoothstep(0.,.73,1.-st.y)+.3*crown;
    }
    float edge=pow(1.-min(1.,abs(dot(n,v))),4.);
    float metal=(id==5 || id==8 || id==9)?1.:.24;
    vec3 shine=metal*vec3(.27,.46,.64)*edge*visibility;
    shine+=vec3(.88,.74,.62)*(.16+metal*.42)*visibility*
           pow(max(0.,dot(n,normalize(v+key))),38.);
    for(int i=0;i<4;i++) {
        vec3 d=lamps[i].xyz-point;
        vec3 fill=i==0 ? vec3(.115,.20,.26) : vec3(0.);
        float falloff=1./(1.+dot(d,d)*.8);
        vec3 radiance=(fill+lamps[i].w*1.18*tints[i].rgb)*falloff;
        light+=radiance;
        shine+=radiance*(.05+.5*pow(max(0.,dot(n,normalize(normalize(d)+v))),24.));
    }
    vec3 rgb=albedo*light+shine;
    if (id==3) rgb+=albedo*albedo*(.85+.22*sin(time*4.));
    if (id==2) rgb+=vec3(.09,.38,.47)*pow(1.-abs(dot(normalize(n),v)),4.);
    if (id==4) {
        vec3 stars=texture(atlas,vec3(point.xy*.22+time*.012,4.)).rgb;
        rgb=albedo*vec3(.58,.49,1.18)+vec3(.38,.65,1.2)*stars*stars;
    }
    if(id==6) {
        vec3 glow=biome==1?vec3(.9,.23,.03):(biome==2?vec3(.53,.13,.94):vec3(.04,.68,.87));
        rgb=rgb*vec3(.69,.65,.69)+pow(albedo.g,2.)*glow*(1.3+.3*sin(time+point.x));
    }
    if(id==8) {
        float pulse=.68+.32*sin(2.*time-1.7*point.x+.82*point.y);
        rgb+=vec3(.05,.41,1.)*pulse*pow(albedo.b,4.);
    }
    if(id==7) {
        vec3 foam=texture(atlas,vec3(st*vec2(.72,1.3)-vec2(.4,time*.27),7.)).rgb;
        float intensity=albedo.g*.68+foam.b*.32;
        rgb=mix(albedo,foam,.36)+.23*pow(uv.y,5.);
        if(biome==1) rgb=vec3(1.,.36,.035)*pow(intensity,3.)*2.;
        if(biome==2) rgb=vec3(.48,.23,1.)*intensity*intensity;
        rgb+=vec3(.72,.89,1.)*(.16+.21*foam.b)*pow(1.-uv.y,12.);
    }
    // Compress only highlights so stacked lamps keep material texture.
    vec3 over=max(rgb-.78,vec3(0.));
    rgb=min(rgb,vec3(.78))+.22*over/(over+.22);
    depth=1./gl_FragCoord.w;
    rgb=mix(rgb,mist,1.-exp(-.0026*depth*depth));
    color=vec4(rgb.bgr,0.);
}
