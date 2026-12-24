#version 330
in vec3 point, normal, pigment;
in float emission;
in vec3 localPoint;
uniform vec3 eye;
uniform vec4 lamps[4];
layout(location=0) out vec4 color;
layout(location=1) out float depth;
void main(){
    vec3 n=normalize(normal), v=normalize(eye-point);
    vec3 key=normalize(vec3(-.45,-.3,.83)+.42*v);
    vec3 halfDir=normalize(v+key);
    float rim=pow(1.-clamp(dot(v,n),0.,1.),3.);
    vec3 light=vec3(.32,.37,.48)+n.z*.21+vec3(.93,.82,.71)*max(dot(n,key),0.);
    vec3 spec=vec3(.21)*pow(max(dot(halfDir,n),0.),38.);
    for(int i=0;i<4;i++){
        vec3 delta=lamps[i].xyz-point;
        light+=vec3(1.,.55,.22)*lamps[i].w*1.1/(.85+dot(delta,delta));
    }
    vec3 rgb=pigment*(light+emission)+spec+rim*vec3(.08,.23,.39);
    // Object-space grain stays attached when a joint bends.
    vec3 g=fract(localPoint*vec3(117.,141.,129.));
    g+=dot(g,g.yzx+19.19);
    float grain=fract((g.x+g.y)*g.z)-.5;
    rgb*=.95+.18*grain+.07*localPoint.z;
    depth=1./gl_FragCoord.w;
    rgb=mix(rgb,vec3(.1,.19,.31),1.-exp(-.0016*depth*depth));
    color=vec4(rgb.bgr,1.);
}
