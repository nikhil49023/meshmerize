// Render the mission's LED command through an explicit Gazebo transport topic.
// Callback only changes an atomic; all ECM changes stay on the simulation thread.
#include <atomic>
#include <gz/plugin/Register.hh>
#include <gz/msgs/boolean.pb.h>
#include <gz/msgs/visual.pb.h>
#include <gz/transport/Node.hh>
#include <gz/sim/System.hh>
#include <gz/sim/Model.hh>
#include <gz/sim/components/Name.hh>
#include <gz/sim/components/ParentEntity.hh>
#include <gz/sim/components/Visual.hh>
#include <gz/sim/components/VisualCmd.hh>

namespace meshmerize {
class FinishLed final : public gz::sim::System, public gz::sim::ISystemConfigure,
                        public gz::sim::ISystemPreUpdate {
  std::atomic<bool> requested{false};
  bool displayed=true;
  gz::sim::Entity model=gz::sim::kNullEntity,visual=gz::sim::kNullEntity;
  gz::transport::Node transport;
public:
  void Configure(const gz::sim::Entity& entity,const std::shared_ptr<const sdf::Element>&,
                 gz::sim::EntityComponentManager&,gz::sim::EventManager&) override {
    model=entity;
    transport.Subscribe("/meshmerize/finish_led",&FinishLed::OnLed,this);
  }
  void OnLed(const gz::msgs::Boolean& message) {requested.store(message.data());}
  void PreUpdate(const gz::sim::UpdateInfo&,gz::sim::EntityComponentManager& ecm) override {
    if(visual==gz::sim::kNullEntity) {
      const auto link=gz::sim::Model(model).LinkByName(ecm,"base_link");
      visual=ecm.EntityByComponents(gz::sim::components::ParentEntity(link),
        gz::sim::components::Name("indicator_led_visual"),gz::sim::components::Visual());
    }
    const bool on=requested.load();
    if(visual==gz::sim::kNullEntity || on==displayed)return;
    displayed=on;
    gz::msgs::Visual message;message.set_id(visual);message.set_name("indicator_led_visual");
    auto* material=message.mutable_material();
    for(auto* color:{material->mutable_ambient(),material->mutable_diffuse(),material->mutable_emissive()}) {
      color->set_r(on?1:.08);color->set_g(0);color->set_b(0);color->set_a(1);
    }
    material->mutable_emissive()->set_r(on?1:0);
    ecm.SetComponentData<gz::sim::components::VisualCmd>(visual,message);
  }
};
}
GZ_ADD_PLUGIN(meshmerize::FinishLed,gz::sim::System,meshmerize::FinishLed::ISystemConfigure,meshmerize::FinishLed::ISystemPreUpdate)
