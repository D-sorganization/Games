#version 330
in vec3 point, uv;
uniform sampler2DArray atlas;
uniform sampler2D sky;
uniform float heading,shift;
uniform vec3 eye;
uniform vec4 lamps[4];
uniform float time;
uniform int biome;
layout(location=0) out vec4 color;
layout(location=1) out float depth;
void main() {
    int id = int(uv.z+.5);
    if(id==10){
        vec2 coord=vec2(heading+uv.x*.25,1.+(uv.y-.5-.5*shift)*720./810.);
        float fog=smoothstep(.94,1.15,coord.y);
        coord.y=1.-abs(1.-coord.y);
        color=vec4(mix(texture(sky,coord).bgr,vec3(.31,.19,.1),fog),0.);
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
    if (id==4) st = gl_FragCoord.xy*.002+time*.007;
    if(id==7) st+=vec2(.014*sin(uv.y*22.+time*4.),-time*.53);
    vec3 albedo=texture(atlas,vec3(st,uv.z)).rgb;
    if(id==6) {
        vec3 w=pow(abs(n),vec3(4.));
        w/=dot(w,vec3(1.));
        vec3 t=point*.63;
        albedo=texture(atlas,vec3(t.xy,6.)).rgb*w.z+texture(atlas,vec3(t.xz,6.)).rgb*w.y+texture(atlas,vec3(t.yz,6.)).rgb*w.x;
    }
    float sun=max(0.,dot(n,vec3(.54,-.41,.74)));
    vec3 light=vec3(.56,.64,.81)+vec3(.75,.68,.58)*sun;
    if(id==1) light*=1.52;
    if(id==0 && abs(n.z)<.5) light*=.68+.32*smoothstep(.0,.55,1.-st.y);
    vec3 shine=vec3(0);
    for(int i=0;i<4;i++) {
        vec3 d=lamps[i].xyz-point;
        float k=(i==0?.3:0.)+lamps[i].w*3.;
        vec3 tint=mix(vec3(.45,.81,1.),vec3(1.7,.56,.14),min(1.,lamps[i].w));
        vec3 radiance=k*tint/(1.+dot(d,d)*.65);
        light+=radiance;
        shine+=radiance*(.05+.5*pow(max(0.,dot(n,normalize(normalize(d)+v))),24.));
    }
    vec3 rgb=albedo*light+shine;
    if (id==3) rgb+=albedo*albedo*(.85+.22*sin(time*4.));
    if (id==2) rgb+=vec3(.09,.38,.47)*pow(1.-abs(dot(normalize(n),v)),4.);
    if (id==4) rgb=albedo;
    if(id==6) {
        vec3 glow=biome==1?vec3(.9,.23,.03):(biome==2?vec3(.53,.13,.94):vec3(.04,.68,.87));
        rgb=rgb*vec3(.69,.65,.69)+pow(albedo.g,2.)*glow*(1.3+.3*sin(time+point.x));
    }
    if(id==8) rgb+=vec3(.05,.43,.95)*pow(albedo.b,4.);
    if(id==7) {
        vec3 foam=texture(atlas,vec3(st*vec2(.72,1.3)-vec2(.4,time*.27),7.)).rgb;
        float intensity=albedo.g*.68+foam.b*.32;
        rgb=mix(albedo,foam,.36)+.23*pow(uv.y,5.);
        if(biome==1) rgb=vec3(1.,.36,.035)*pow(intensity,3.)*2.;
        if(biome==2) rgb=vec3(.48,.23,1.)*intensity*intensity;
        rgb+=vec3(.72,.89,1.)*(.16+.21*foam.b)*pow(1.-uv.y,12.);
    }
    depth=1./gl_FragCoord.w;
    rgb=mix(rgb,vec3(.1,.19,.31),1.-exp(-.0016*depth*depth));
    color=vec4(rgb.bgr,0.);
}
