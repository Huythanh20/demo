# UML Diagrams

## 2.4.1 Class Diagram

```plantuml
@startuml
top to bottom direction
skinparam classAttributeIconSize 0

class User {
  +id: UUID
  +email: string
  +full_name: string
  +role: string
  +account_type: string
  +is_active: bool
}

class Tutor {
  +id: UUID
  +user_id: UUID
  +headline: string
  +hourly_rate: float
  +rating_avg: float
  +verification_status: string
}

class Course {
  +id: UUID
  +tutor_id: UUID
  +title: string
  +subject: string
  +grade_level: string
  +price: float
  +is_published: bool
}

class SessionSlot {
  +id: UUID
  +course_id: UUID
  +starts_at: datetime
  +duration_minutes: int
  +meeting_url: string
  +status: string
}

class CartItem {
  +id: UUID
  +user_id: UUID
  +course_id: UUID
  +quantity: int
  +unit_price: float
}

class Order {
  +id: UUID
  +user_id: UUID
  +status: string
  +subtotal: float
  +discount: float
  +total: float
  +currency: string
}

class OrderItem {
  +id: UUID
  +order_id: UUID
  +course_id: UUID
  +quantity: int
  +unit_price: float
}

class Payment {
  +id: UUID
  +order_id: UUID
  +provider: string
  +provider_ref: string
  +amount: float
  +status: string
  +idempotency_key: string
}

class Review {
  +id: UUID
  +user_id: UUID
  +course_id: UUID
  +tutor_id: UUID
  +rating: int
  +status: string
}

class Wishlist {
  +id: UUID
  +user_id: UUID
  +course_id: UUID
  +tutor_id: UUID
}

class Editorial {
  +id: UUID
  +author_id: UUID
  +title: string
  +slug: string
  +status: string
}

class RefreshToken {
  +id: UUID
  +user_id: UUID
  +jti: string
  +expires_at: datetime
  +revoked_at: datetime
}

User "1" --> "0..1" Tutor : has profile
Tutor "1" --> "0..*" Course : creates
Course "1" --> "0..*" SessionSlot : schedules

User "1" --> "0..*" CartItem : owns
Course "1" --> "0..*" CartItem : appears in

User "1" --> "0..*" Order : places
Order "1" --> "1..*" OrderItem : contains
Course "1" --> "0..*" OrderItem : purchased as
Order "1" --> "0..*" Payment : paid by

User "1" --> "0..*" Review : writes
Course "1" --> "0..*" Review : receives

User "1" --> "0..*" Wishlist : keeps
Course "1" --> "0..*" Wishlist : bookmarked in

User "1" --> "0..*" Editorial : authors
User "1" --> "0..*" RefreshToken : owns
@enduml
```

## 2.4.2 Sequence Diagram

```plantuml
@startuml
autonumber
actor Student
boundary WebAppUI
control CatalogController
control CartController
control OrderController
control PaymentController
entity Course
entity CartItem
entity Order
entity Payment
participant "Payment Provider" as PSP

Student -> WebAppUI: Tim khoa hoc + chon khoa hoc
WebAppUI -> CatalogController: listCourses(filters)
CatalogController -> Course: query published courses
Course --> CatalogController: danh sach khoa hoc
CatalogController --> WebAppUI: courses

Student -> WebAppUI: Them vao gio
WebAppUI -> CartController: upsertCartItem(courseId, qty)
CartController -> Course: get course by id
Course --> CartController: course(price)
CartController -> CartItem: save/update cart item
CartItem --> CartController: cart item
CartController --> WebAppUI: cart updated

Student -> WebAppUI: Dat hang
WebAppUI -> OrderController: createOrder(items)
OrderController -> Order: create pending order
Order --> OrderController: order(id,total)
OrderController --> WebAppUI: order created

Student -> WebAppUI: Thanh toan
WebAppUI -> PaymentController: createPaymentIntent(orderId,idempotencyKey)
PaymentController -> Payment: create pending payment
Payment --> PaymentController: provider_ref
PaymentController --> WebAppUI: payment intent

WebAppUI -> PSP: Redirect/confirm payment
PSP -> PaymentController: webhook(status,succeeded)
PaymentController -> Payment: update payment status
PaymentController -> Order: set order paid
PaymentController --> WebAppUI: payment success
WebAppUI --> Student: Hien thi ket qua thanh toan
@enduml
```

## 2.4.3 Robustness Diagram

```plantuml
@startuml
left to right direction
skinparam classAttributeIconSize 0

class WebAppUI <<boundary>> {
  +dangNhap()
  +timKiemKhoaHoc()
  +themVaoGio()
  +taoDonHang()
  +thanhToan()
}

class AuthController <<control>> {
  +login()
  +refreshToken()
}

class CatalogController <<control>> {
  +listCourses()
  +getCourse()
}

class CartController <<control>> {
  +upsertCartItem()
  +listCartItems()
}

class OrderController <<control>> {
  +createOrder()
  +cancelOrder()
}

class PaymentController <<control>> {
  +createPaymentIntent()
  +processWebhook()
}

class User <<entity>>
class Course <<entity>>
class CartItem <<entity>>
class Order <<entity>>
class OrderItem <<entity>>
class Payment <<entity>>

WebAppUI --> AuthController : xac thuc
WebAppUI --> CatalogController : xem catalog
WebAppUI --> CartController : cap nhat gio
WebAppUI --> OrderController : checkout
WebAppUI --> PaymentController : thanh toan

AuthController --> User
CatalogController --> Course
CartController --> CartItem
CartController --> Course
OrderController --> Order
OrderController --> OrderItem
OrderController --> CartItem
PaymentController --> Payment
PaymentController --> Order
@enduml
```
