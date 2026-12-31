#version 330
in vec3 pos, tex;
out vec3 point, uv;
uniform vec3 eye;
uniform vec4 view;
uniform float shift;
void main() {
    if(tex.z==10.) {
        uv=vec3(.5*pos.xy+.5,10.);
        point=vec3(0);
        gl_Position=vec4(pos.xy,.999999,1.);
        return;
    }
    vec3 delta = pos - eye;
    float z = dot(delta.xy, view.xy);
    float x = dot(delta.xy, vec2(-view.y, view.x));
    gl_Position = vec4(x * view.z, shift*z - delta.z*view.w, z*1.0006-.06, z);
    point = pos;
    uv = tex;
}
