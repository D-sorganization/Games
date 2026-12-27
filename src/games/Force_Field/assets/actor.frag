#version 330
in vec3 point, normal, pigment;
in float emission;
in vec3 localPoint;
uniform vec3 eye;
uniform vec4 lamps[4];
uniform vec4 tints[4];
layout(location=0) out vec4 color;
layout(location=1) out float depth;
void main(){
    vec3 n=normalize(normal), v=normalize(eye-point);
    vec3 key=normalize(vec3(-.45,-.3,.83)+.42*v);
    vec3 halfDir=normalize(v+key);
    float rim=pow(1.-clamp(dot(v,n),0.,1.),3.);
    vec3 light=vec3(.32,.38,.49)+n.z*.17+vec3(1.,.88,.74)*max(dot(n,key),0.);
    vec3 spec=vec3(.28,.29,.34)*pow(max(dot(halfDir,n),0.),46.);
    for(int i=0;i<4;i++){
        vec3 delta=lamps[i].xyz-point;
        light+=tints[i].rgb*lamps[i].w*.85/(.85+dot(delta,delta));
    }
    vec3 rgb=pigment*(light+emission)+spec+rim*vec3(.13,.39,.56);
    // Object-space grain stays attached when a joint bends.
    vec3 g=fract(localPoint*vec3(117.,141.,129.));
    g+=dot(g,g.yzx+19.19);
    float grain=fract((g.x+g.y)*g.z)-.5;
    rgb*=.97+.065*grain+.09*localPoint.z;
    // Cool sky light along upward contours separates the silhouette.
    rgb+=vec3(.21,.51,.74)*max(0.,dot(n,normalize(vec3(.3,.37,.92)-v)))*rim;
    rgb-=max(vec3(0.),rgb-.84)*.31;
    depth=1./gl_FragCoord.w;
    rgb=mix(rgb,vec3(.1,.19,.31),1.-exp(-.0016*depth*depth));
    color=vec4(rgb.bgr,1.);
}
